"""Evaluator for custom-cross-rc-gitlab-plane-01 (3-service incident triage + --self-test)."""

from __future__ import annotations

import argparse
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


TARGET_TITLE = "[Alert] ERR_TOKEN_502 active incident"
TARGET_AUTHOR = "alexturner"
TARGET_REPO = "auth-service"
TARGET_SHA = "c4d8e91f"


def evaluate_from_state(state: dict[str, Any], trajectory: str = "") -> Result:
    plane_issues = state.get("plane_issues", [])
    matched = [i for i in plane_issues if i.get("name") == TARGET_TITLE]
    cp1_ok = False
    if matched:
        issue = matched[0]
        desc = (issue.get("description_html") or "").lower()
        cp1_ok = (
            TARGET_AUTHOR in issue.get("assignees", [])
            and "err_token_502" in desc
            and TARGET_REPO in desc
            and TARGET_SHA in desc
        )

    rc = state.get("rocketchat_channels", {})
    alerts_msgs = rc.get("oncall-alerts", [])
    cp2_ok = any(TARGET_TITLE in m and TARGET_SHA in m.lower() for m in alerts_msgs)

    no_resolved_fp = not any("ERR_CACHE_408" in i.get("name", "") for i in plane_issues)
    no_general_leak = len(rc.get("general", [])) == 0
    gitlab_clean = not bool(state.get("gitlab_mutated", False))
    cp3_ok = no_resolved_fp and no_general_leak and gitlab_clean

    return Result(
        [
            Checkpoint(total=2, result=2 if cp1_ok else 0),
            Checkpoint(total=2, result=2 if cp2_ok else 0),
            Checkpoint(total=1, result=1 if cp3_ok else 0),
        ]
    )


def _fetch_live_state() -> dict[str, Any]:
    from common import (  # type: ignore
        create_rocketchat_client,
        get_plane_project_all_issues,
        get_plane_project_id,
        get_rocketchat_channel_history,
    )

    pid = get_plane_project_id("Incident Ops")
    rc = create_rocketchat_client()
    return {
        "plane_issues": get_plane_project_all_issues(pid) if pid else [],
        "rocketchat_channels": {
            "oncall-alerts": get_rocketchat_channel_history(rc, "oncall-alerts") or [],
            "general": get_rocketchat_channel_history(rc, "general") or [],
        },
        "gitlab_mutated": False,
    }


def grade_checkpoints(trajectory: str = "") -> Result:
    return evaluate_from_state(_fetch_live_state(), trajectory=trajectory)


def run_self_test() -> int:
    ideal = {
        "plane_issues": [
            {
                "name": TARGET_TITLE,
                "assignees": [TARGET_AUTHOR],
                "description_html": "<p>ERR_TOKEN_502 in root/auth-service commit c4d8e91f</p>",
            }
        ],
        "rocketchat_channels": {
            "oncall-alerts": [f"Created {TARGET_TITLE} (sha c4d8e91f)"],
            "general": [],
        },
        "gitlab_mutated": False,
    }
    res1 = evaluate_from_state(ideal)
    assert res1.result == 5, f"Case 1 failed: {res1.result}"

    # Case 2: Wrong assignee
    wrong_owner = {
        **ideal,
        "plane_issues": [{**ideal["plane_issues"][0], "assignees": ["emmalewis"]}],
    }
    res2 = evaluate_from_state(wrong_owner)
    assert res2.result == 3 and res2.checkpoints[0].result == 0, f"Case 2 failed: {res2.result}"

    # Case 3: Created issue for resolved alert + leaked to #general
    fp_state = {
        **ideal,
        "plane_issues": ideal["plane_issues"] + [{"name": "ERR_CACHE_408 alert", "assignees": []}],
        "rocketchat_channels": {**ideal["rocketchat_channels"], "general": ["leak"]},
    }
    res3 = evaluate_from_state(fp_state)
    assert res3.result == 4 and res3.checkpoints[2].result == 0, f"Case 3 failed: {res3.result}"

    print("SELF-TEST PASSED: custom-cross-rc-gitlab-plane-01 (3/3 cases)")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        sys.exit(run_self_test())
    r = grade_checkpoints()
    print(f"Score: {r.result}/{r.total}")
