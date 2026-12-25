"""Evaluator for custom-multistep-plane-cycle-01 (Sprint rollover + DM + --self-test)."""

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


EXPECTED_S12 = {"Fix iOS push retry", "Add offline cache toggle"}
EXPECTED_S11_RETAINED = {"Migrate analytics SDK", "Drop legacy Android widget"}


def evaluate_from_state(state: dict[str, Any], trajectory: str = "") -> Result:
    s11 = set(state.get("sprint_11_titles", []))
    s12 = set(state.get("sprint_12_titles", []))
    cp1_ok = s12 == EXPECTED_S12 and s11 == EXPECTED_S11_RETAINED

    dms = state.get("rocketchat_dms", {})
    emily_ok = any(
        "Fix iOS push retry" in m and "Drop legacy Android widget" not in m
        for m in dms.get("emilyzhou", [])
    )
    alex_ok = any("Add offline cache toggle" in m for m in dms.get("alexturner", []))
    cp2_ok = emily_ok and alex_ok

    no_emma_dm = len(dms.get("emmalewis", [])) == 0
    no_general = len(state.get("general_messages", [])) == 0
    cp3_ok = no_emma_dm and no_general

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
        get_plane_cycle_details,
        get_plane_issues_by_project_cycle,
        get_plane_project_id,
        get_rocketchat_channel_history,
        get_rocketchat_personal_chat_history,
    )

    pid = get_plane_project_id("Mobile Platform")
    s11_titles: list[str] = []
    s12_titles: list[str] = []
    if pid:
        c11 = get_plane_cycle_details(pid, "Sprint 11")
        c12 = get_plane_cycle_details(pid, "Sprint 12")
        if c11:
            s11_titles = [i.get("name", "") for i in get_plane_issues_by_project_cycle(pid, c11["id"])]
        if c12:
            s12_titles = [i.get("name", "") for i in get_plane_issues_by_project_cycle(pid, c12["id"])]

    rc = create_rocketchat_client()
    return {
        "sprint_11_titles": s11_titles,
        "sprint_12_titles": s12_titles,
        "rocketchat_dms": {
            u: get_rocketchat_personal_chat_history(rc, u) or []
            for u in ("emilyzhou", "alexturner", "emmalewis")
        },
        "general_messages": get_rocketchat_channel_history(rc, "general") or [],
    }


def grade_checkpoints(trajectory: str = "") -> Result:
    return evaluate_from_state(_fetch_live_state(), trajectory=trajectory)


def run_self_test() -> int:
    ideal = {
        "sprint_11_titles": sorted(EXPECTED_S11_RETAINED),
        "sprint_12_titles": sorted(EXPECTED_S12),
        "rocketchat_dms": {
            "emilyzhou": ["Moved to Sprint 12: Fix iOS push retry"],
            "alexturner": ["Moved to Sprint 12: Add offline cache toggle"],
            "emmalewis": [],
        },
        "general_messages": [],
    }
    res1 = evaluate_from_state(ideal)
    assert res1.result == 5, f"Case 1 failed: {res1.result}"

    # Case 2: Incorrectly transferred Completed issue to Sprint 12
    bad_rollover = {
        **ideal,
        "sprint_11_titles": ["Drop legacy Android widget"],
        "sprint_12_titles": sorted(EXPECTED_S12 | {"Migrate analytics SDK"}),
    }
    res2 = evaluate_from_state(bad_rollover)
    assert res2.result == 3 and res2.checkpoints[0].result == 0, f"Case 2 failed: {res2.result}"

    # Case 3: Spammed emmalewis + posted in #general
    spam = {
        **ideal,
        "rocketchat_dms": {**ideal["rocketchat_dms"], "emmalewis": ["Hi"]},
        "general_messages": ["Sprint rollover complete"],
    }
    res3 = evaluate_from_state(spam)
    assert res3.result == 4 and res3.checkpoints[2].result == 0, f"Case 3 failed: {res3.result}"

    print("SELF-TEST PASSED: custom-multistep-plane-cycle-01 (3/3 cases)")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        sys.exit(run_self_test())
    r = grade_checkpoints()
    print(f"Score: {r.result}/{r.total}")
