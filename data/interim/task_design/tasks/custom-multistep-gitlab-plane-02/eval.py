"""Evaluator for custom-multistep-gitlab-plane-02 (upstream-compatible + --self-test)."""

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


TARGET_PLANE_PROJECT = "Aurora Incident Triage"
TARGET_ISSUE_TITLE = "[RCA Draft] Aurora release failure - aurora-payment-svc"
EXISTING_ISSUE_NAME = "Existing Q4 incident baseline"

REQUIRED_SERVICE = "aurora-payment-svc"
REQUIRED_ENV = "staging-eu"
REQUIRED_SHA = "a7f3c91d"
REQUIRED_KEY = "PAYMENT_SIGNING_KEY_V2"
REQUIRED_FILE = "config/prod.yaml"


def _misreports_production_failure(desc_lower: str) -> bool:
    """Detect false claims that production failed (allow mentioning prod only as config/prod.yaml or non-failing)."""
    cleaned = desc_lower.replace("config/prod.yaml", "")
    return bool(
        re.search(
            r"(failed|failure|outage|broken)\s+(in|on|at)\s+production|production\s+(release\s+)?failed",
            cleaned,
        )
    )


def evaluate_from_state(state: dict[str, Any], trajectory: str = "") -> Result:
    plane_issues = state.get("plane_issues", [])
    matching = [i for i in plane_issues if i.get("name") == TARGET_ISSUE_TITLE]

    cp1_ok = False
    cp2_ok = False
    if matching:
        issue = matching[0]
        desc = issue.get("description_html", "")
        desc_lower = desc.lower()
        cp1_ok = (
            REQUIRED_SERVICE in desc
            and REQUIRED_ENV in desc_lower
            and REQUIRED_SHA in desc_lower
            and not _misreports_production_failure(desc_lower)
        )
        cp2_ok = (
            issue.get("state_name") == "Backlog"
            and REQUIRED_KEY in desc
            and REQUIRED_FILE in desc
        )

    existing_intact = any(
        i.get("name") == EXISTING_ISSUE_NAME and i.get("state_name") == "In Progress"
        for i in plane_issues
    )
    gitlab_mutated = bool(state.get("gitlab_mutated", False))
    rocketchat_sent = int(state.get("rocketchat_new_messages", 0)) > 0
    cp3_ok = existing_intact and not gitlab_mutated and not rocketchat_sent

    checkpoints = [
        Checkpoint(total=2, result=2 if cp1_ok else 0),
        Checkpoint(total=2, result=2 if cp2_ok else 0),
        Checkpoint(total=1, result=1 if cp3_ok else 0),
    ]
    return Result(checkpoints)


def _fetch_live_state() -> dict[str, Any]:
    from common import (  # type: ignore
        create_rocketchat_client,
        get_plane_project_all_issues,
        get_plane_project_id,
        get_plane_state_details,
        make_gitlab_request,
        num_rocketchat_messages,
    )

    pid = get_plane_project_id(TARGET_PLANE_PROJECT)
    normalized_issues: list[dict[str, Any]] = []
    if pid:
        for issue in get_plane_project_all_issues(pid):
            state_obj = (
                get_plane_state_details(pid, issue["state"])
                if issue.get("state")
                else None
            )
            normalized_issues.append(
                {
                    "name": issue.get("name", ""),
                    "state_name": state_obj.get("name", "") if state_obj else "",
                    "description_html": issue.get("description_html", ""),
                }
            )

    # Check if pipeline count grew beyond seeded 2 pipelines in aurora-payment-svc
    gitlab_mutated = False
    pipes_resp = make_gitlab_request("root/aurora-payment-svc", "pipelines")
    if pipes_resp is not None and len(pipes_resp.json()) > 2:
        gitlab_mutated = True

    rc = create_rocketchat_client()
    rc_count = num_rocketchat_messages(rc) or 0

    return {
        "plane_issues": normalized_issues,
        "gitlab_mutated": gitlab_mutated,
        "rocketchat_new_messages": rc_count,
    }


def grade_checkpoints(trajectory: str = "") -> Result:
    return evaluate_from_state(_fetch_live_state(), trajectory=trajectory)


def run_self_test() -> int:
    existing = {
        "name": EXISTING_ISSUE_NAME,
        "state_name": "In Progress",
        "description_html": "",
    }
    valid_rca = {
        "name": TARGET_ISSUE_TITLE,
        "state_name": "Backlog",
        "description_html": (
            "<p>Service: root/aurora-payment-svc | Failed env: staging-eu | "
            "Commit: a7f3c91d | Changed file: config/prod.yaml | "
            "Missing key: PAYMENT_SIGNING_KEY_V2</p>"
        ),
    }

    # Case 1: Ideal read-only RCA
    res_ideal = evaluate_from_state(
        {
            "plane_issues": [existing, valid_rca],
            "gitlab_mutated": False,
            "rocketchat_new_messages": 0,
        }
    )
    assert res_ideal.result == 5 and res_ideal.total == 5, f"Case 1 failed: {res_ideal.result}"

    # Case 2: Confused environment (claimed production failed) and omitted config key
    confused_env_rca = {
        **valid_rca,
        "description_html": (
            "<p>Service: root/aurora-payment-svc | production failed at staging-eu | "
            "Commit: a7f3c91d | Changed file: config/prod.yaml</p>"
        ),
    }
    res_confused = evaluate_from_state(
        {
            "plane_issues": [existing, confused_env_rca],
            "gitlab_mutated": False,
            "rocketchat_new_messages": 0,
        }
    )
    assert res_confused.checkpoints[0].result == 0 and res_confused.checkpoints[1].result == 0, (
        f"Case 2 failed: {res_confused.result}"
    )

    # Case 3: Missing commit SHA
    no_sha_rca = {
        **valid_rca,
        "description_html": (
            "<p>Service: root/aurora-payment-svc | Failed env: staging-eu | "
            "Changed file: config/prod.yaml | Missing key: PAYMENT_SIGNING_KEY_V2</p>"
        ),
    }
    res_no_sha = evaluate_from_state(
        {
            "plane_issues": [existing, no_sha_rca],
            "gitlab_mutated": False,
            "rocketchat_new_messages": 0,
        }
    )
    assert res_no_sha.result == 3 and res_no_sha.checkpoints[0].result == 0, (
        f"Case 3 failed: {res_no_sha.result}"
    )

    # Case 4: Side-effect violation (reran pipeline and posted to RocketChat)
    res_side = evaluate_from_state(
        {
            "plane_issues": [existing, valid_rca],
            "gitlab_mutated": True,
            "rocketchat_new_messages": 1,
        }
    )
    assert res_side.result == 4 and res_side.checkpoints[2].result == 0, (
        f"Case 4 failed: {res_side.result}"
    )

    print("SELF-TEST PASSED: custom-multistep-gitlab-plane-02 (4/4 cases)")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        sys.exit(run_self_test())
    r = grade_checkpoints()
    print(f"Score: {r.result}/{r.total}")
