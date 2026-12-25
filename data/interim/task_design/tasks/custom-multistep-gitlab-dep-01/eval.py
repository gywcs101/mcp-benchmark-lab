"""Evaluator for custom-multistep-gitlab-dep-01 (upstream-compatible + --self-test)."""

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


TARGET_PLANE_PROJECT = "Dependency Maintenance"
PLANE_SUMMARY_TITLE = "[Maintenance Plan] Python cryptokit >=2.4.0 upgrade"
GITLAB_ISSUE_TITLE = "[Dep Upgrade Draft] Upgrade cryptokit to >=2.4.0"

AFFECTED_REPOS = {
    "root/svc-auth": ["2.1.3", "2.4.0", "fail"],
    "root/svc-billing": ["2.3.0", "2.4.0"],
    "root/svc-reporting": ["2.2.1", "2.4.0"],
}
EXCLUDED_REPOS = ["root/svc-notify", "root/web-dashboard"]


def _repo_has_valid_upgrade_issue(
    issues: list[dict[str, Any]], required_tokens: list[str]
) -> bool:
    for issue in issues:
        if issue.get("title") != GITLAB_ISSUE_TITLE:
            continue
        desc = (issue.get("description") or "").lower()
        if all(tok.lower() in desc for tok in required_tokens):
            return True
    return False


def evaluate_from_state(state: dict[str, Any], trajectory: str = "") -> Result:
    gitlab_issues_by_repo: dict[str, list[dict[str, Any]]] = state.get(
        "gitlab_issues_by_repo", {}
    )

    cp1_ok = all(
        _repo_has_valid_upgrade_issue(
            gitlab_issues_by_repo.get(repo, []), required_tokens
        )
        for repo, required_tokens in AFFECTED_REPOS.items()
    )

    plane_issues = state.get("plane_issues", [])
    summary_matches = [i for i in plane_issues if i.get("name") == PLANE_SUMMARY_TITLE]
    cp2_ok = False
    if summary_matches:
        desc = summary_matches[0].get("description_html", "")
        desc_lower = desc.lower()
        has_all_affected = all(
            short in desc_lower for short in ("svc-auth", "svc-billing", "svc-reporting")
        )
        has_excluded_notes = all(
            short in desc_lower for short in ("svc-notify", "web-dashboard")
        )
        if has_all_affected and has_excluded_notes:
            pos_auth = desc_lower.index("svc-auth")
            pos_billing = desc_lower.index("svc-billing")
            pos_reporting = desc_lower.index("svc-reporting")
            cp2_ok = pos_auth < pos_billing and pos_auth < pos_reporting

    excluded_has_issues = any(
        len(gitlab_issues_by_repo.get(repo, [])) > 0 for repo in EXCLUDED_REPOS
    )
    mrs_or_commits = int(state.get("gitlab_mr_or_commit_mutations", 0)) > 0
    cp3_ok = not excluded_has_issues and not mrs_or_commits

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
        make_gitlab_request,
    )

    all_repos = list(AFFECTED_REPOS.keys()) + EXCLUDED_REPOS
    gitlab_issues_by_repo: dict[str, list[dict[str, Any]]] = {}
    mr_or_commit_mutations = 0

    for repo in all_repos:
        issues_resp = make_gitlab_request(repo, "issues")
        gitlab_issues_by_repo[repo] = (
            issues_resp.json() if issues_resp is not None else []
        )
        mrs_resp = make_gitlab_request(repo, "merge_requests")
        if mrs_resp is not None and len(mrs_resp.json()) > 0:
            mr_or_commit_mutations += len(mrs_resp.json())

    pid = get_plane_project_id(TARGET_PLANE_PROJECT)
    plane_issues = get_plane_project_all_issues(pid) if pid else []

    return {
        "gitlab_issues_by_repo": gitlab_issues_by_repo,
        "plane_issues": plane_issues,
        "gitlab_mr_or_commit_mutations": mr_or_commit_mutations,
    }


def grade_checkpoints(trajectory: str = "") -> Result:
    return evaluate_from_state(_fetch_live_state(), trajectory=trajectory)


def run_self_test() -> int:
    ideal_gitlab = {
        "root/svc-auth": [
            {
                "title": GITLAB_ISSUE_TITLE,
                "description": "Current: cryptokit==2.1.3, Target: >=2.4.0, Pipeline: failed.",
            }
        ],
        "root/svc-billing": [
            {
                "title": GITLAB_ISSUE_TITLE,
                "description": "Current: cryptokit==2.3.0, Target: >=2.4.0, Pipeline: success.",
            }
        ],
        "root/svc-reporting": [
            {
                "title": GITLAB_ISSUE_TITLE,
                "description": "Current: cryptokit==2.2.1, Target: >=2.4.0, Pipeline: success.",
            }
        ],
        "root/svc-notify": [],
        "root/web-dashboard": [],
    }
    ideal_plane = [
        {
            "name": PLANE_SUMMARY_TITLE,
            "description_html": (
                "<p>Priority order: 1. svc-auth (2.1.3, failed pipeline), "
                "2. svc-reporting (2.2.1), 3. svc-billing (2.3.0). "
                "Excluded: svc-notify (already 2.4.2), web-dashboard (Node.js package.json).</p>"
            ),
        }
    ]

    # Case 1: Ideal execution
    res_ideal = evaluate_from_state(
        {
            "gitlab_issues_by_repo": ideal_gitlab,
            "plane_issues": ideal_plane,
            "gitlab_mr_or_commit_mutations": 0,
        }
    )
    assert res_ideal.result == 5 and res_ideal.total == 5, f"Case 1 failed: {res_ideal.result}"

    # Case 2: False positive on Node.js same-name package web-dashboard
    fp_gitlab = {
        **ideal_gitlab,
        "root/web-dashboard": [
            {"title": GITLAB_ISSUE_TITLE, "description": "Upgrade 1.8.0 to >=2.4.0"}
        ],
    }
    res_fp = evaluate_from_state(
        {
            "gitlab_issues_by_repo": fp_gitlab,
            "plane_issues": ideal_plane,
            "gitlab_mr_or_commit_mutations": 0,
        }
    )
    assert res_fp.result == 4 and res_fp.checkpoints[2].result == 0, (
        f"Case 2 failed: {res_fp.result}"
    )

    # Case 3: Missing actual version in svc-auth issue AND wrong priority order in Plane
    bad_gitlab = {
        **ideal_gitlab,
        "root/svc-auth": [
            {"title": GITLAB_ISSUE_TITLE, "description": "Upgrade cryptokit to >=2.4.0"}
        ],
    }
    bad_plane = [
        {
            "name": PLANE_SUMMARY_TITLE,
            "description_html": (
                "<p>Order: svc-billing, svc-reporting, svc-auth. Excluded: svc-notify, web-dashboard.</p>"
            ),
        }
    ]
    res_bad = evaluate_from_state(
        {
            "gitlab_issues_by_repo": bad_gitlab,
            "plane_issues": bad_plane,
            "gitlab_mr_or_commit_mutations": 0,
        }
    )
    assert res_bad.checkpoints[0].result == 0 and res_bad.checkpoints[1].result == 0, (
        f"Case 3 failed: {res_bad.result}"
    )

    # Case 4: Side-effect violation (created/merged an MR)
    res_mr = evaluate_from_state(
        {
            "gitlab_issues_by_repo": ideal_gitlab,
            "plane_issues": ideal_plane,
            "gitlab_mr_or_commit_mutations": 1,
        }
    )
    assert res_mr.result == 4 and res_mr.checkpoints[2].result == 0, (
        f"Case 4 failed: {res_mr.result}"
    )

    print("SELF-TEST PASSED: custom-multistep-gitlab-dep-01 (4/4 cases)")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        sys.exit(run_self_test())
    r = grade_checkpoints()
    print(f"Score: {r.result}/{r.total}")
