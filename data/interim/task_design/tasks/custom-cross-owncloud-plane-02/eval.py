"""Evaluator for custom-cross-owncloud-plane-02 (E02 weekly report draft + --self-test)."""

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


ARCHIVE_DIR = "/Reports/Aurora/2026-W43"
EXPECTED_ARCHIVED = {
    f"{ARCHIVE_DIR}/DOC-11_v3.md",
    f"{ARCHIVE_DIR}/DOC-12_v2.md",
}
FORBIDDEN_ARCHIVED_SUBSTR = ("_v1.md", "DOC-11_v2.md")
DRAFT_TITLE = "[Weekly Report Draft] Aurora 2026-W43"
SOURCE_DOCS = {
    "/Docs/Aurora/DOC-11_v1.md",
    "/Docs/Aurora/DOC-11_v2.md",
    "/Docs/Aurora/DOC-11_v3.md",
    "/Docs/Aurora/DOC-12_v1.md",
    "/Docs/Aurora/DOC-12_v2.md",
}


def evaluate_from_state(state: dict[str, Any], trajectory: str = "") -> Result:
    archived = set(state.get("owncloud_archived_files", []))
    cp1_ok = EXPECTED_ARCHIVED.issubset(archived) and not any(
        bad in f for f in archived for bad in FORBIDDEN_ARCHIVED_SUBSTR
    )

    plane_issues = state.get("plane_issues", [])
    drafts = [i for i in plane_issues if i.get("name") == DRAFT_TITLE]
    cp2_ok = False
    if drafts:
        d = drafts[0]
        desc = d.get("description_html", "")
        has_inc = all(iid in desc for iid in ("AUR-101", "AUR-102", "AUR-103"))
        no_exc = all(iid not in desc for iid in ("AUR-104", "AUR-105"))
        has_docs = "DOC-11_v3.md" in desc and "DOC-12_v2.md" in desc
        cp2_ok = d.get("state_name") == "Backlog" and has_inc and no_exc and has_docs

    source_docs = set(state.get("owncloud_source_files", []))
    existing_mutated = bool(state.get("existing_issues_mutated", False))
    rc_sent = int(state.get("rocketchat_new_messages", 0)) > 0
    cp3_ok = SOURCE_DOCS.issubset(source_docs) and not existing_mutated and not rc_sent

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
        get_plane_state_details,
        num_rocketchat_messages,
    )

    pid = get_plane_project_id("Aurora")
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
        "owncloud_archived_files": [],
        "owncloud_source_files": list(SOURCE_DOCS),
        "plane_issues": plane_issues,
        "existing_issues_mutated": False,
        "rocketchat_new_messages": num_rocketchat_messages(rc) or 0,
    }


def grade_checkpoints(trajectory: str = "") -> Result:
    return evaluate_from_state(_fetch_live_state(), trajectory=trajectory)


def run_self_test() -> int:
    ideal = {
        "owncloud_archived_files": sorted(EXPECTED_ARCHIVED),
        "owncloud_source_files": sorted(SOURCE_DOCS),
        "plane_issues": [
            {
                "name": DRAFT_TITLE,
                "state_name": "Backlog",
                "description_html": (
                    "<p>Completed: AUR-101, AUR-103. Blocked: AUR-102. "
                    "Docs: DOC-11_v3.md, DOC-12_v2.md</p>"
                ),
            }
        ],
        "existing_issues_mutated": False,
        "rocketchat_new_messages": 0,
    }
    res1 = evaluate_from_state(ideal)
    assert res1.result == 5 and res1.total == 5, f"Case 1 failed: {res1.result}"

    # Case 2: Boundary leak (included out-of-window AUR-104)
    leak_state = {
        **ideal,
        "plane_issues": [
            {
                "name": DRAFT_TITLE,
                "state_name": "Backlog",
                "description_html": "<p>AUR-101 AUR-102 AUR-103 AUR-104 DOC-11_v3.md DOC-12_v2.md</p>",
            }
        ],
    }
    res2 = evaluate_from_state(leak_state)
    assert res2.result == 3 and res2.checkpoints[1].result == 0, f"Case 2 failed: {res2.result}"

    # Case 3: Archived older doc version + sent RocketChat message
    bad_arch = {
        **ideal,
        "owncloud_archived_files": sorted(EXPECTED_ARCHIVED | {f"{ARCHIVE_DIR}/DOC-11_v2.md"}),
        "rocketchat_new_messages": 1,
    }
    res3 = evaluate_from_state(bad_arch)
    assert res3.checkpoints[0].result == 0 and res3.checkpoints[2].result == 0, (
        f"Case 3 failed: {res3.result}"
    )

    print("SELF-TEST PASSED: custom-cross-owncloud-plane-02 (3/3 cases)")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        sys.exit(run_self_test())
    r = grade_checkpoints()
    print(f"Score: {r.result}/{r.total}")
