"""Export frontend-ready custom_tasks_catalog.json for research-evidence-hub."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data" / "interim" / "task_design"
STATS_PATH = DATA_DIR / "existing_task_stats.json"
TASKS_DIR = DATA_DIR / "tasks"
OUT_PATH = DATA_DIR / "custom_tasks_catalog.json"


def infer_category(task_id: str) -> str:
    if task_id.startswith("custom-cross-"):
        return "cross_server"
    if task_id.startswith("custom-multistep-"):
        return "multistep_dependency"
    if task_id.startswith("custom-unsolvable-"):
        return "insufficient_or_permission"
    return "other"


def main() -> None:
    stats = json.loads(STATS_PATH.read_text(encoding="utf-8"))
    tac_dist = stats["tac_analysis"]["server_count_distribution"]

    tasks = []
    cat_counts: Counter[str] = Counter()
    solv_counts: Counter[str] = Counter()
    srv_count_dist: Counter[str] = Counter()
    domain_counts: Counter[str] = Counter()

    for tdir in sorted(p for p in TASKS_DIR.iterdir() if p.is_dir()):
        spec = json.loads((tdir / "task_spec.json").read_text(encoding="utf-8"))
        prompt = (tdir / "task_prompt.md").read_text(encoding="utf-8").strip()
        tags = spec["taxonomy_tags"]
        category = infer_category(spec["task_id"])

        cat_counts[category] += 1
        solv_counts[spec["solvability"]] += 1
        srv_count_dist[str(tags["server_count"])] += 1
        domain_counts[tags["domain"]] += 1

        tasks.append(
            {
                "task_id": spec["task_id"],
                "title": spec["title"],
                "category": category,
                "solvability": spec["solvability"],
                "paired_base_task_id": spec.get("paired_base_task_id"),
                "taxonomy_tags": tags,
                "paper_references": spec.get("paper_references", []),
                "minimal_oracle_tools_count": len(spec["tool_annotations"]["minimal_oracle_tools"]),
                "minimal_oracle_tools": spec["tool_annotations"]["minimal_oracle_tools"],
                "blocked_tools": spec["tool_annotations"].get("blocked_tools", []),
                "dependency_edges_count": len(spec.get("dependency_edges", [])),
                "no_side_effect_targets": spec.get("no_side_effect_targets", []),
                "eval_mode": spec["evaluation"]["mode"],
                "checkpoints_count": len(spec["evaluation"]["checkpoints"]),
                "prompt_preview": prompt,
            }
        )

    catalog = {
        "schema_version": "1.0",
        "baseline_summary": {
            "source_repo": "Reza-esfandiarpoor/the-mcp-company",
            "tac_tasks_count": stats["summary"]["tac_tasks_count"],
            "azure_tasks_count_excluded": stats["summary"]["azure_tasks_count"],
            "local_4_services_tools_count": stats["local_mcp_catalog"]["counts"]["local_4_services_total_known"],
            "tac_server_count_distribution": tac_dist,
            "tac_tasks_in_shared_oracle_toolsets": stats["tac_analysis"]["tasks_in_shared_oracle_toolsets"],
            "tac_unsolvable_tasks_count": 0,
        },
        "custom_tasks_summary": {
            "total_custom_tasks": len(tasks),
            "by_category": dict(cat_counts),
            "by_solvability": dict(solv_counts),
            "by_server_count": dict(sorted(srv_count_dist.items())),
            "by_domain": dict(sorted(domain_counts.items())),
            "unique_papers_cited": sorted(
                {ref["paper"] for t in tasks for ref in t["paper_references"]}
            ),
        },
        "tasks": tasks,
    }

    OUT_PATH.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Exported {len(tasks)} custom tasks to {OUT_PATH}")
    print(f"Summary: {catalog['custom_tasks_summary']}")


if __name__ == "__main__":
    main()
