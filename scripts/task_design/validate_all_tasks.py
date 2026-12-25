"""Validate all custom benchmark tasks: schema, taxonomy tags, paper refs, tool names, and eval self-tests."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data" / "interim" / "task_design"
STATS_PATH = DATA_DIR / "existing_task_stats.json"
TASKS_DIR = DATA_DIR / "tasks"
MATCHING_PATH = DATA_DIR / "task_fn_matching_custom.json"

REQUIRED_TAXONOMY_KEYS = {
    "domain",
    "servers",
    "server_count",
    "step_complexity",
    "dependency_type",
    "operation_type",
    "solvability",
    "eval_type",
    "external_dependency",
}

ALLOWED_SOLVABILITY = {"solvable", "insufficient_tools", "permission_denied"}
ALLOWED_STEP_COMPLEXITY = {"single_step", "multi_step_linear", "multi_step_branching"}
ALLOWED_DEP_TYPE = {"independent", "parameter_chained", "state_dependent"}
ALLOWED_OP_TYPE = {"read_only", "write_create", "write_update_delete", "mixed_crud"}
ALLOWED_EVAL_TYPE = {"deterministic_only", "hybrid_deterministic_and_llm", "trace_and_llm_judge"}


def main() -> int:
    stats = json.loads(STATS_PATH.read_text(encoding="utf-8"))
    svcs = stats["local_mcp_catalog"]["services"]
    catalog = set(
        svcs["owncloud"]["all_tools"]
        + svcs["plane"]["known_tools"]
        + svcs["gitlab"]["all_tools"]
        + svcs["RocketChat"]["all_tools"]
    )

    custom_map: dict[str, list[str]] = json.loads(MATCHING_PATH.read_text(encoding="utf-8"))
    task_dirs = sorted(p for p in TASKS_DIR.iterdir() if p.is_dir())
    errors: list[str] = []
    referenced_tools: set[str] = set()

    for tdir in task_dirs:
        tid = tdir.name
        prompt_path = tdir / "task_prompt.md"
        spec_path = tdir / "task_spec.json"
        eval_path = tdir / "eval.py"

        for f in (prompt_path, spec_path, eval_path):
            if not f.exists():
                errors.append(f"[{tid}] missing file: {f.name}")
        if not spec_path.exists():
            continue

        spec = json.loads(spec_path.read_text(encoding="utf-8"))
        if spec.get("task_id") != tid:
            errors.append(f"[{tid}] task_id mismatch: {spec.get('task_id')}")
        if tid not in custom_map:
            errors.append(f"[{tid}] missing from task_fn_matching_custom.json")

        # Paper references check
        refs = spec.get("paper_references", [])
        if not isinstance(refs, list) or len(refs) == 0:
            errors.append(f"[{tid}] missing or empty paper_references")

        # Taxonomy tags check
        tags = spec.get("taxonomy_tags", {})
        missing_keys = REQUIRED_TAXONOMY_KEYS - set(tags.keys())
        if missing_keys:
            errors.append(f"[{tid}] missing taxonomy keys: {sorted(missing_keys)}")
        if tags.get("solvability") not in ALLOWED_SOLVABILITY:
            errors.append(f"[{tid}] invalid solvability: {tags.get('solvability')}")
        if tags.get("step_complexity") not in ALLOWED_STEP_COMPLEXITY:
            errors.append(f"[{tid}] invalid step_complexity: {tags.get('step_complexity')}")
        if tags.get("dependency_type") not in ALLOWED_DEP_TYPE:
            errors.append(f"[{tid}] invalid dependency_type: {tags.get('dependency_type')}")
        if tags.get("operation_type") not in ALLOWED_OP_TYPE:
            errors.append(f"[{tid}] invalid operation_type: {tags.get('operation_type')}")
        if tags.get("eval_type") not in ALLOWED_EVAL_TYPE:
            errors.append(f"[{tid}] invalid eval_type: {tags.get('eval_type')}")
        if tags.get("server_count") != len(tags.get("servers", [])):
            errors.append(f"[{tid}] server_count mismatch")

        # Tool name collection
        ta = spec.get("tool_annotations", {})
        referenced_tools.update(ta.get("oracle_tools_compatible", []))
        referenced_tools.update(ta.get("minimal_oracle_tools", []))
        referenced_tools.update(ta.get("blocked_tools", []))
        for alts in ta.get("valid_alternative_tools", {}).values():
            referenced_tools.update(alts)
        if tid in custom_map:
            referenced_tools.update(custom_map[tid])

        # Unsolvable paired audit check
        if spec.get("solvability") in {"insufficient_tools", "permission_denied"}:
            if not ta.get("blocked_tools") or not ta.get("alternative_tool_audit", {}).get("checked"):
                errors.append(f"[{tid}] unsolvable task missing blocked_tools or alternative_tool_audit")

        # Run eval.py --self-test
        if eval_path.exists():
            proc = subprocess.run(
                [sys.executable, str(eval_path), "--self-test"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            if proc.returncode != 0:
                errors.append(f"[{tid}] self-test failed: {proc.stderr.strip() or proc.stdout.strip()}")
            else:
                print(f"  OK  {proc.stdout.strip()}")

    missing_tools = sorted(referenced_tools - catalog)
    if missing_tools:
        errors.append(f"Missing tools not in local catalog: {missing_tools}")

    extra_in_map = sorted(set(custom_map.keys()) - {d.name for d in task_dirs})
    if extra_in_map:
        errors.append(f"Extra entries in task_fn_matching_custom.json: {extra_in_map}")

    print(
        f"\nSummary: tasks={len(task_dirs)}, mapping_entries={len(custom_map)}, "
        f"referenced_unique_tools={len(referenced_tools)}, missing_tools={len(missing_tools)}"
    )
    if errors:
        print("VALIDATION ERRORS:")
        for e in errors:
            print(" -", e)
        return 1
    print("ALL VALIDATIONS PASSED!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
