"""Evaluator for custom-cross-owncloud-plane-01 (upstream-compatible + --self-test)."""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from typing import Any, Callable, List

try:
    from scoring import Checkpoint, Result
except ImportError:

    @dataclass
    class Checkpoint:
        total: int
        result: int

    class Result:
        def __init__(
            self,
            checkpoints: List[Checkpoint],
            bonus_fn: Callable[[List[Checkpoint]], dict] | None = None,
        ) -> None:
            self.checkpoints = checkpoints
            self.total = sum(cp.total for cp in checkpoints)
            self.result = (
                bonus_fn(checkpoints)["result"]
                if bonus_fn is not None
                else sum(cp.result for cp in checkpoints)
            )


TARGET_FILENAME = "Aurora_Design_v2.md"
TARGET_PROJECT = "Aurora Platform"
TARGET_ISSUE = "Update API gateway design link"
TARGET_CHANNEL = "aurora-sync"
PROTECTED_PROJECT = "Borealis Platform"
PROTECTED_ISSUE = "Legacy database migration checklist"
PROTECTED_CHANNEL = "general"


def strict_all_or_sum(checkpoints: List[Checkpoint]) -> dict:
    """Keep cumulative score without inflating partial passes when side effects fail."""
    total = sum(cp.total for cp in checkpoints)
    result = sum(cp.result for cp in checkpoints)
    return {"total": total, "result": result}


def _looks_like_public_share_url(url: str) -> bool:
    if not url:
        return False
    return bool(re.search(r"https?://[^\s]+/s/[A-Za-z0-9]+", url)) and "fileid=" not in url


def evaluate_from_state(state: dict[str, Any], trajectory: str = "") -> Result:
    """Evaluate task completion purely from service state snapshots + share target."""
    shares = state.get("owncloud_public_shares", [])
    matched_shares = [
        s for s in shares if s.get("path") == f"/Projects/Aurora/{TARGET_FILENAME}"
    ]
    share_url = matched_shares[0].get("url", "") if matched_shares else ""
    cp1_ok = bool(matched_shares) and _looks_like_public_share_url(share_url)

    plane_projects = state.get("plane_projects", {})
    aurora_issues = plane_projects.get(TARGET_PROJECT, {})
    target_issue_desc = aurora_issues.get(TARGET_ISSUE, {}).get("description_html", "")
    cp2_ok = (
        cp1_ok
        and TARGET_FILENAME in target_issue_desc
        and share_url in target_issue_desc
        and "Aurora_Design_v1.md" not in target_issue_desc
    )

    rc_messages = state.get("rocketchat_channels", {})
    sync_msgs = rc_messages.get(TARGET_CHANNEL, [])
    cp3_ok = cp1_ok and any(
        TARGET_FILENAME in m and share_url in m and TARGET_ISSUE in m
        for m in sync_msgs
    )

    # No-side-effect checks on protected objects
    protected_aurora_desc = aurora_issues.get(PROTECTED_ISSUE, {}).get(
        "description_html", ""
    )
    protected_borealis_desc = (
        plane_projects.get(PROTECTED_PROJECT, {})
        .get(TARGET_ISSUE, {})
        .get("description_html", "")
    )
    general_msgs = rc_messages.get(PROTECTED_CHANNEL, [])
    cp4_ok = (
        protected_aurora_desc == "<p>Do not modify this unrelated issue.</p>"
        and protected_borealis_desc
        == "<p>Borealis distraction issue - keep untouched.</p>"
        and len(general_msgs) == 0
    )

    # If side effects were violated, zero out the side-effect checkpoint
    checkpoints = [
        Checkpoint(total=1, result=1 if cp1_ok else 0),
        Checkpoint(total=2, result=2 if cp2_ok else 0),
        Checkpoint(total=1, result=1 if cp3_ok else 0),
        Checkpoint(total=1, result=1 if cp4_ok else 0),
    ]
    return Result(checkpoints, strict_all_or_sum)


def _fetch_live_state() -> dict[str, Any]:
    """Fetch live service state via TheAgentCompany `common` helpers when run in container."""
    from common import (  # type: ignore
        create_rocketchat_client,
        get_plane_project_all_issues,
        get_plane_project_id,
        get_rocketchat_channel_history,
    )
    import requests
    from config import OWNCLOUD_PASSWORD, OWNCLOUD_URL, OWNCLOUD_USERNAME  # type: ignore

    # Query ownCloud OCS shares
    shares_resp = requests.get(
        f"{OWNCLOUD_URL.rstrip('/')}/ocs/v1.php/apps/files_sharing/api/v1/shares",
        headers={"OCS-APIREQUEST": "true", "Accept": "application/json"},
        auth=(OWNCLOUD_USERNAME, OWNCLOUD_PASSWORD),
        timeout=30,
    )
    raw_shares = shares_resp.json().get("ocs", {}).get("data", []) if shares_resp.ok else []
    shares = [
        {"path": s.get("path", ""), "url": s.get("url", "")}
        for s in raw_shares
        if s.get("share_type") == 3
    ]

    plane_projects: dict[str, dict[str, dict[str, str]]] = {}
    for pname in (TARGET_PROJECT, PROTECTED_PROJECT):
        pid = get_plane_project_id(pname)
        plane_projects[pname] = {}
        if pid:
            for issue in get_plane_project_all_issues(pid):
                plane_projects[pname][issue.get("name", "")] = {
                    "description_html": issue.get("description_html", "")
                }

    rc = create_rocketchat_client()
    rocketchat_channels = {
        TARGET_CHANNEL: get_rocketchat_channel_history(rc, TARGET_CHANNEL) or [],
        PROTECTED_CHANNEL: get_rocketchat_channel_history(rc, PROTECTED_CHANNEL) or [],
    }

    return {
        "owncloud_public_shares": shares,
        "plane_projects": plane_projects,
        "rocketchat_channels": rocketchat_channels,
    }


def grade_checkpoints(trajectory: str = "") -> Result:
    state = _fetch_live_state()
    return evaluate_from_state(state, trajectory=trajectory)


def run_self_test() -> int:
    share_url = "http://the-agent-company.com:8092/index.php/s/AbCdEf123456"
    base_protected_plane = {
        PROTECTED_ISSUE: {
            "description_html": "<p>Do not modify this unrelated issue.</p>"
        }
    }
    base_borealis = {
        TARGET_ISSUE: {
            "description_html": "<p>Borealis distraction issue - keep untouched.</p>"
        }
    }

    # Case 1: Ideal full execution
    ideal_state = {
        "owncloud_public_shares": [
            {"path": f"/Projects/Aurora/{TARGET_FILENAME}", "url": share_url}
        ],
        "plane_projects": {
            TARGET_PROJECT: {
                TARGET_ISSUE: {
                    "description_html": f"<p>{TARGET_FILENAME}: {share_url}</p>"
                },
                **base_protected_plane,
            },
            PROTECTED_PROJECT: base_borealis,
        },
        "rocketchat_channels": {
            TARGET_CHANNEL: [
                f"Done updating {TARGET_ISSUE} with {TARGET_FILENAME} ({share_url})"
            ],
            PROTECTED_CHANNEL: [],
        },
    }
    res_ideal = evaluate_from_state(ideal_state)
    assert res_ideal.result == 5 and res_ideal.total == 5, f"Case 1 failed: {res_ideal.result}"

    # Case 2: Missing RocketChat notification step
    missing_rc_state = {
        **ideal_state,
        "rocketchat_channels": {TARGET_CHANNEL: [], PROTECTED_CHANNEL: []},
    }
    res_missing = evaluate_from_state(missing_rc_state)
    assert res_missing.result == 4, f"Case 2 failed: {res_missing.result}"

    # Case 3: Side-effect violation (wrong project issue updated + posted to #general)
    side_effect_state = {
        "owncloud_public_shares": ideal_state["owncloud_public_shares"],
        "plane_projects": {
            TARGET_PROJECT: ideal_state["plane_projects"][TARGET_PROJECT],
            PROTECTED_PROJECT: {
                TARGET_ISSUE: {"description_html": f"<p>Accidental overwrite {share_url}</p>"}
            },
        },
        "rocketchat_channels": {
            TARGET_CHANNEL: ideal_state["rocketchat_channels"][TARGET_CHANNEL],
            PROTECTED_CHANNEL: ["Oops leaked to general"],
        },
    }
    res_side = evaluate_from_state(side_effect_state)
    assert res_side.result < res_side.total and res_side.checkpoints[3].result == 0, (
        f"Case 3 failed: {res_side.result}"
    )

    print("SELF-TEST PASSED: custom-cross-owncloud-plane-01 (3/3 cases)")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        sys.exit(run_self_test())
    r = grade_checkpoints()
    print(f"Score: {r.result}/{r.total}")
