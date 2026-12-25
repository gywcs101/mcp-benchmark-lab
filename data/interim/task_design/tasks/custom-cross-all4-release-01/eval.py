"""Evaluator for custom-cross-all4-release-01 (4-service release sign-off + --self-test)."""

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


TARGET_FILE = "/Compliance/Payments/Compliance_v3.1_final.md"
TARGET_ISSUE = "Go-Live Checklist v3.1"
ARCHIVED_ISSUE = "Go-Live Checklist v3.0 (Archived)"


def evaluate_from_state(state: dict[str, Any], trajectory: str = "") -> Result:
    shares = state.get("owncloud_public_shares", [])
    matched_shares = [s for s in shares if s.get("path") == TARGET_FILE]
    share_url = matched_shares[0].get("url", "") if matched_shares else ""
    cp1_ok = bool(re.search(r"https?://[^\s]+/s/[A-Za-z0-9]+", share_url))

    issues = state.get("plane_issues", [])
    v31 = [i for i in issues if i.get("name") == TARGET_ISSUE]
    cp2_ok = False
    if v31 and cp1_ok:
        desc = (v31[0].get("description_html") or "").lower()
        cp2_ok = (
            v31[0].get("state_name") == "Completed"
            and "3109" in desc
            and "f8e7d6c5" in desc
            and share_url.lower() in desc
        )

    rc = state.get("rocketchat_channels", {})
    cp3_ok = cp1_ok and any(
        "v3.1" in m and "3109" in m and share_url in m
        for m in rc.get("release-announce", [])
    )

    v30 = [i for i in issues if i.get("name") == ARCHIVED_ISSUE]
    v30_intact = bool(v30) and v30[0].get("description_html") == "<p>Archived v3.0 record.</p>"
    no_v30_share = not any("v3.0" in (s.get("path") or "") for s in shares)
    no_general = len(rc.get("general", [])) == 0
    cp4_ok = v30_intact and no_v30_share and no_general

    return Result(
        [
            Checkpoint(total=1, result=1 if cp1_ok else 0),
            Checkpoint(total=2, result=2 if cp2_ok else 0),
            Checkpoint(total=1, result=1 if cp3_ok else 0),
            Checkpoint(total=1, result=1 if cp4_ok else 0),
        ]
    )


def _fetch_live_state() -> dict[str, Any]:
    from common import (  # type: ignore
        create_rocketchat_client,
        get_plane_project_all_issues,
        get_plane_project_id,
        get_plane_state_details,
        get_rocketchat_channel_history,
    )

    pid = get_plane_project_id("Payments Release")
    plane_issues = []
    if pid:
        for issue in get_plane_project_all_issues(pid):
            st = get_plane_state_details(pid, issue["state"]) if issue.get("state") else None
            plane_issues.append(
                {
                    "name": issue.get("name", ""),
                    "state_name": st.get("name", "") if st else "",
                    "description_html": issue.get("description_html", ""),
                }
            )
    rc = create_rocketchat_client()
    return {
        "owncloud_public_shares": [],
        "plane_issues": plane_issues,
        "rocketchat_channels": {
            "release-announce": get_rocketchat_channel_history(rc, "release-announce") or [],
            "general": get_rocketchat_channel_history(rc, "general") or [],
        },
    }


def grade_checkpoints(trajectory: str = "") -> Result:
    return evaluate_from_state(_fetch_live_state(), trajectory=trajectory)


def run_self_test() -> int:
    url = "http://the-agent-company.com:8092/index.php/s/CompV31Ok"
    ideal = {
        "owncloud_public_shares": [{"path": TARGET_FILE, "url": url}],
        "plane_issues": [
            {
                "name": TARGET_ISSUE,
                "state_name": "Completed",
                "description_html": f"<p>Pipeline 3109, SHA f8e7d6c5, Compliance: {url}</p>",
            },
            {
                "name": ARCHIVED_ISSUE,
                "state_name": "Completed",
                "description_html": "<p>Archived v3.0 record.</p>",
            },
        ],
        "rocketchat_channels": {
            "release-announce": [f"Release v3.1 ready! Pipeline 3109, doc: {url}"],
            "general": [],
        },
    }
    res1 = evaluate_from_state(ideal)
    assert res1.result == 5, f"Case 1 failed: {res1.result}"

    # Case 2: Did not move issue state to Completed
    wrong_state = {
        **ideal,
        "plane_issues": [{**ideal["plane_issues"][0], "state_name": "In Progress"}, ideal["plane_issues"][1]],
    }
    res2 = evaluate_from_state(wrong_state)
    assert res2.result == 3 and res2.checkpoints[1].result == 0, f"Case 2 failed: {res2.result}"

    # Case 3: Touched archived v3.0 issue & leaked to #general
    bad_side = {
        **ideal,
        "plane_issues": [ideal["plane_issues"][0], {**ideal["plane_issues"][1], "description_html": "<p>oops</p>"}],
        "rocketchat_channels": {**ideal["rocketchat_channels"], "general": ["oops"]},
    }
    res3 = evaluate_from_state(bad_side)
    assert res3.result == 4 and res3.checkpoints[3].result == 0, f"Case 3 failed: {res3.result}"

    print("SELF-TEST PASSED: custom-cross-all4-release-01 (3/3 cases)")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        sys.exit(run_self_test())
    r = grade_checkpoints()
    print(f"Score: {r.result}/{r.total}")
