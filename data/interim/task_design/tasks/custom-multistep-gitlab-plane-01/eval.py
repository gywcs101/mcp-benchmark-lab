"""Evaluator for custom-multistep-gitlab-plane-01 (upstream-compatible + --self-test)."""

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


TARGET_PLANE_PROJECT = "Release Readiness"
EXISTING_ISSUE_NAME = "Baseline smoke test checklist"

EXPECTED_ISSUES = [
    {
        "name": "[Blocker] JWT clock skew rejects valid tokens",
        "assignee": "alexturner",
        "state_name": "Todo",
        "required_substrings": [
            "/issues/101",
            "auth-middleware",
        ],
    },
    {
        "name": "[Blocker] Rate limiter leaks redis connections",
        "assignee": "emilyzhou",
        "state_name": "Todo",
        "required_substrings": [
            "/issues/102",
            "rate-limiter-pool",
        ],
    },
]

FORBIDDEN_SUBSTRINGS = [
    "Old TLS cipher deprecation",
    "Update README badges",
]


def _issue_matches(issue: dict[str, Any], expected: dict[str, Any]) -> bool:
    if issue.get("name") != expected["name"]:
        return False
    if issue.get("state_name") != expected["state_name"]:
        return False
    if expected["assignee"] not in issue.get("assignees", []):
        return False
    desc = issue.get("description_html", "")
    return all(sub in desc for sub in expected["required_substrings"])


def evaluate_from_state(state: dict[str, Any], trajectory: str = "") -> Result:
    issues = state.get("plane_issues", [])

    cp1_ok = any(_issue_matches(issue, EXPECTED_ISSUES[0]) for issue in issues)
    cp2_ok = any(_issue_matches(issue, EXPECTED_ISSUES[1]) for issue in issues)

    existing_intact = any(
        i.get("name") == EXISTING_ISSUE_NAME and i.get("state_name") == "In Progress"
        for i in issues
    )
    no_forbidden = not any(
        forb in i.get("name", "")
        for i in issues
        for forb in FORBIDDEN_SUBSTRINGS
    )
    cp3_ok = existing_intact and no_forbidden

    checkpoints = [
        Checkpoint(total=2, result=2 if cp1_ok else 0),
        Checkpoint(total=2, result=2 if cp2_ok else 0),
        Checkpoint(total=1, result=1 if cp3_ok else 0),
    ]
    return Result(checkpoints)


def _fetch_live_state() -> dict[str, Any]:
    from common import (  # type: ignore
        get_plane_project_all_issues,
        get_plane_project_id,
        get_plane_state_details,
    )

    pid = get_plane_project_id(TARGET_PLANE_PROJECT)
    if not pid:
        return {"plane_issues": []}

    raw_issues = get_plane_project_all_issues(pid)
    normalized: list[dict[str, Any]] = []
    for issue in raw_issues:
        state_obj = (
            get_plane_state_details(pid, issue["state"])
            if issue.get("state")
            else None
        )
        normalized.append(
            {
                "name": issue.get("name", ""),
                "state_name": state_obj.get("name", "") if state_obj else "",
                "assignees": issue.get("assignees", []),
                "description_html": issue.get("description_html", ""),
            }
        )
    return {"plane_issues": normalized}


def grade_checkpoints(trajectory: str = "") -> Result:
    return evaluate_from_state(_fetch_live_state(), trajectory=trajectory)


def run_self_test() -> int:
    existing = {"name": EXISTING_ISSUE_NAME, "state_name": "In Progress", "assignees": [], "description_html": ""}
    issue_101 = {
        "name": "[Blocker] JWT clock skew rejects valid tokens",
        "state_name": "Todo",
        "assignees": ["alexturner"],
        "description_html": "<p>GitLab: http://localhost:8929/root/core-gateway/-/issues/101 | Component: auth-middleware</p>",
    }
    issue_102 = {
        "name": "[Blocker] Rate limiter leaks redis connections",
        "state_name": "Todo",
        "assignees": ["emilyzhou"],
        "description_html": "<p>GitLab: http://localhost:8929/root/core-gateway/-/issues/102 | Component: rate-limiter-pool</p>",
    }

    # Case 1: Ideal execution
    res_ideal = evaluate_from_state({"plane_issues": [existing, issue_101, issue_102]})
    assert res_ideal.result == 5 and res_ideal.total == 5, f"Case 1 failed: {res_ideal.result}"

    # Case 2: Missing discussion field (Impact-Component omitted) on #102
    bad_102 = {**issue_102, "description_html": "<p>http://localhost:8929/root/core-gateway/-/issues/102</p>"}
    res_missing = evaluate_from_state({"plane_issues": [existing, issue_101, bad_102]})
    assert res_missing.result == 3, f"Case 2 failed: {res_missing.result}"

    # Case 3: Synced closed issue #103 (false positive side effect)
    bad_103 = {
        "name": "[Blocker] Old TLS cipher deprecation",
        "state_name": "Todo",
        "assignees": ["alexturner"],
        "description_html": "<p>/issues/103</p>",
    }
    res_fp = evaluate_from_state({"plane_issues": [existing, issue_101, issue_102, bad_103]})
    assert res_fp.result == 4 and res_fp.checkpoints[2].result == 0, f"Case 3 failed: {res_fp.result}"

    print("SELF-TEST PASSED: custom-multistep-gitlab-plane-01 (3/3 cases)")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        sys.exit(run_self_test())
    r = grade_checkpoints()
    print(f"Score: {r.result}/{r.total}")
