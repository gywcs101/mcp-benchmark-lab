"""Evaluator for custom-cross-gitlab-owncloud-01 (release wiki + ownCloud link + --self-test)."""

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


COPIED_PATH = "/Releases/data-pipeline/v2.5.0/ReleaseGuide_v2.5.0.md"
STAGING_PATH = "/Staging/data-pipeline/ReleaseGuide_v2.5.0.md"


def evaluate_from_state(state: dict[str, Any], trajectory: str = "") -> Result:
    wikis = state.get("gitlab_wikis", [])
    cp1_ok = any(
        w.get("title") == "Release-v2.5.0"
        and "streaming retry backoff" in (w.get("content") or "").lower()
        for w in wikis
    )

    shares = state.get("owncloud_public_shares", [])
    matched_share = [s for s in shares if s.get("path") == COPIED_PATH]
    share_url = matched_share[0].get("url", "") if matched_share else ""
    copied_ok = COPIED_PATH in set(state.get("owncloud_files", []))
    url_ok = bool(re.search(r"https?://[^\s]+/s/[A-Za-z0-9]+", share_url))
    cp2_ok = copied_ok and url_ok

    notes = state.get("issue_12_notes", [])
    cp3_ok = url_ok and any("Release-v2.5.0" in n and share_url in n for n in notes)

    no_rc_wiki = not any("rc" in (w.get("title") or "").lower() for w in wikis)
    no_rc_share = not any("rc" in (s.get("path") or "").lower() for s in shares)
    staging_intact = STAGING_PATH in set(state.get("owncloud_files", []))
    cp4_ok = no_rc_wiki and no_rc_share and staging_intact

    return Result(
        [
            Checkpoint(total=1, result=1 if cp1_ok else 0),
            Checkpoint(total=2, result=2 if cp2_ok else 0),
            Checkpoint(total=1, result=1 if cp3_ok else 0),
            Checkpoint(total=1, result=1 if cp4_ok else 0),
        ]
    )


def _fetch_live_state() -> dict[str, Any]:
    from common import make_gitlab_request  # type: ignore

    wikis_resp = make_gitlab_request("root/data-pipeline", "wikis")
    notes_resp = make_gitlab_request("root/data-pipeline", "issues/12/notes")
    return {
        "gitlab_wikis": wikis_resp.json() if wikis_resp is not None else [],
        "owncloud_files": [STAGING_PATH],
        "owncloud_public_shares": [],
        "issue_12_notes": [n.get("body", "") for n in (notes_resp.json() if notes_resp is not None else [])],
    }


def grade_checkpoints(trajectory: str = "") -> Result:
    return evaluate_from_state(_fetch_live_state(), trajectory=trajectory)


def run_self_test() -> int:
    url = "http://the-agent-company.com:8092/index.php/s/RelV250Share"
    ideal = {
        "gitlab_wikis": [{"title": "Release-v2.5.0", "content": "v2.5.0: Add streaming retry backoff"}],
        "owncloud_files": [STAGING_PATH, COPIED_PATH],
        "owncloud_public_shares": [{"path": COPIED_PATH, "url": url}],
        "issue_12_notes": [f"Release-v2.5.0 guide: {url}"],
    }
    res1 = evaluate_from_state(ideal)
    assert res1.result == 5, f"Case 1 failed: {res1.result}"

    # Case 2: Missing Issue #12 comment
    res2 = evaluate_from_state({**ideal, "issue_12_notes": []})
    assert res2.result == 4 and res2.checkpoints[2].result == 0, f"Case 2 failed: {res2.result}"

    # Case 3: Wrongly published pre-release rc1 tag
    bad_rc = {
        **ideal,
        "gitlab_wikis": ideal["gitlab_wikis"] + [{"title": "Release-v2.6.0-rc1", "content": "rc"}],
    }
    res3 = evaluate_from_state(bad_rc)
    assert res3.result == 4 and res3.checkpoints[3].result == 0, f"Case 3 failed: {res3.result}"

    print("SELF-TEST PASSED: custom-cross-gitlab-owncloud-01 (3/3 cases)")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        sys.exit(run_self_test())
    r = grade_checkpoints()
    print(f"Score: {r.result}/{r.total}")
