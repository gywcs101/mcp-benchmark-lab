"""Analyze TheMCPCompany task set, Oracle tool mappings, eval scripts, and local MCP tools."""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REPO_DIR = os.environ.get("MCP_BENCH_SRC") or str(REPO_ROOT / "data" / "raw" / "the-mcp-company")


def extract_ast_mcp_tools(py_path: Path) -> list[str]:
    """Extract function names decorated with @mcp.tool from a Python file."""
    tree = ast.parse(py_path.read_text(encoding="utf-8"))
    tools: list[str] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for dec in node.decorator_list:
                if (
                    isinstance(dec, ast.Attribute)
                    and isinstance(dec.value, ast.Name)
                    and dec.value.id == "mcp"
                    and dec.attr == "tool"
                ):
                    tools.append(node.name)
                    break
    return tools


def extract_gitlab_tools(repo_dir: Path) -> dict[str, Any]:
    """Reconstruct exact GitLab MCP tool names exposed by gitlab_mcp.py and gitlab_openapi.py."""
    tools: set[str] = set()

    gitlab_mcp_path = repo_dir / "mcp_servers" / "gitlab_mcp.py"
    custom_tools = extract_ast_mcp_tools(gitlab_mcp_path)
    tools.update(f"gitlab_{name}" for name in custom_tools)

    # npx_useful_tool_names from gitlab_mcp.py with rename rules
    npx_renames = {
        "list_issues": "list_project_issues",
        "create_issue": "create_issue",
        "delete_issue": "delete_issue",
        "get_issue": "get_specific_issue",
        "update_issue": "update_issue",
        "list_issue_discussions": "list_issue_discussions",
        "mr_discussions": "mr_discussions",
        "edit_milestone": "edit_milestone",
        "list_milestones": "list_milestones",
        "create_milestone": "create_milestone",
    }
    tools.update(f"gitlab_{name}" for name in npx_renames.values())

    openapi_path = repo_dir / "data" / "api_specs" / "gitlab_api" / "openapi_v3.yaml"
    spec = yaml.load(openapi_path.read_text(encoding="utf-8"), Loader=yaml.CSafeLoader)
    openapi_tools: list[str] = []
    for path_item in spec.get("paths", {}).values():
        if not isinstance(path_item, dict):
            continue
        for method, req_spec in path_item.items():
            if method.lower() not in {"get", "post", "put", "patch", "delete", "head", "options"}:
                continue
            if not isinstance(req_spec, dict) or "operationId" not in req_spec:
                continue
            opid = req_spec["operationId"].replace("ApiV4", "")
            if len(opid) >= 57:
                name_hash = hashlib.sha256(opid.encode()).hexdigest()[:4]
                opid = name_hash + opid[-45:]
            full_name = f"gitlab_{opid}"
            openapi_tools.append(full_name)
            tools.add(full_name)

    return {
        "total_count": len(tools),
        "custom_python_tools": sorted(f"gitlab_{n}" for n in custom_tools),
        "npx_proxy_tools": sorted(f"gitlab_{n}" for n in npx_renames.values()),
        "openapi_count": len(set(openapi_tools)),
        "all_tools": sorted(tools),
    }


def extract_rocketchat_tools(repo_dir: Path) -> dict[str, Any]:
    """Reconstruct exact RocketChat MCP tool names exposed by rocket_chat_mcp.py."""
    spec_dir = repo_dir / "data" / "api_specs" / "rocket_chat_openapi_specs" / "original"
    loaded_files = [
        "content-management.yaml",
        "integrations.yaml",
        "marketplace-apps.yaml",
        "messaging.yaml",
        "messaging_p2.yaml",
        "miscellaneous.yaml",
        "notifications.yaml",
        "omnichannel.yaml",
        "rooms.yaml",
        "rooms_p2.yaml",
        "settings.yaml",
        "statistics.yaml",
        "user-management.yaml",
    ]
    tools: set[str] = set()
    by_category: dict[str, list[str]] = {}
    for fname in loaded_files:
        fpath = spec_dir / fname
        if not fpath.exists():
            continue
        spec = yaml.load(fpath.read_text(encoding="utf-8"), Loader=yaml.CSafeLoader)
        cat_tools: list[str] = []
        for path_item in spec.get("paths", {}).values():
            if not isinstance(path_item, dict):
                continue
            for method, req_spec in path_item.items():
                if method.lower() not in {"get", "post", "put", "patch", "delete", "head", "options"}:
                    continue
                if not isinstance(req_spec, dict) or "operationId" not in req_spec:
                    continue
                opid = req_spec["operationId"].replace("-api-v1-", "-").replace("-api-", "-")
                opid = re.sub(r"[^a-zA-Z0-9_]+", "_", opid).strip("_")
                if len(opid) >= 53:
                    name_hash = hashlib.sha256(opid.encode()).hexdigest()[:8]
                    opid = name_hash + opid[-45:]
                full_name = f"RocketChat_{opid}"
                tools.add(full_name)
                cat_tools.append(full_name)
        by_category[fname.removesuffix(".yaml")] = sorted(set(cat_tools))

    return {
        "total_count": len(tools),
        "by_spec_file_counts": {k: len(v) for k, v in by_category.items()},
        "all_tools": sorted(tools),
    }


def extract_owncloud_tools(repo_dir: Path) -> dict[str, Any]:
    """Extract exact ownCloud MCP tool names from webdav_mcp.py."""
    webdav_path = repo_dir / "mcp_servers" / "webdav_mcp.py"
    raw_tools = extract_ast_mcp_tools(webdav_path)
    full_tools = sorted(f"owncloud_{name}" for name in raw_tools)
    return {
        "total_count": len(full_tools),
        "all_tools": full_tools,
    }


def extract_plane_tools(repo_dir: Path, matching: dict[str, list[str]]) -> dict[str, Any]:
    """Extract Plane MCP tool names from plane_mcp.py plus observed proxied tools in matching."""
    plane_path = repo_dir / "mcp_servers" / "plane_mcp.py"
    custom_tools = extract_ast_mcp_tools(plane_path)
    # plane_mcp.py explicitly adds a transformed copy of get_issue_using_readable_identifier
    custom_tools_set = {f"plane_{n}" for n in custom_tools} | {
        "plane_get_issue_using_readable_identifier"
    }
    observed_in_oracle = sorted(
        {
            t
            for tools in matching.values()
            for t in tools
            if t.startswith("plane_")
        }
    )
    combined = sorted(custom_tools_set | set(observed_in_oracle))
    return {
        "custom_python_and_transformed_count": len(custom_tools_set),
        "custom_python_and_transformed_tools": sorted(custom_tools_set),
        "observed_in_oracle_matching": observed_in_oracle,
        "known_tools_count": len(combined),
        "known_tools": combined,
        "note": (
            "Full Plane official server (makeplane/plane-mcp-server v0.1.4) is built via npm at "
            "runtime in plane_orig_transport_proxy.py; static extraction covers plane_mcp.py "
            "tools plus tools referenced in task_fn_matching_v1_manual.json."
        ),
    }


def bucket_tool_count(n: int) -> str:
    if n == 0:
        return "0"
    if n == 1:
        return "1"
    if 2 <= n <= 3:
        return "2-3"
    if 4 <= n <= 7:
        return "4-7"
    if 8 <= n <= 10:
        return "8-10"
    return ">10"


def classify_eval_script(text: str) -> dict[str, Any]:
    has_llm = bool(
        re.search(
            r"\b(evaluate_with_llm|evaluate_chat_history_with_llm|litellm|openai|ChatCompletion)\b",
            text,
        )
    )
    body_without_sig = re.sub(r"def\s+grade_checkpoints\s*\([^)]*\)\s*:", "", text)
    has_trajectory_check = bool(re.search(r"\btrajectory\b", body_without_sig))
    services_checked: list[str] = []
    if re.search(r"rocketchat|get_rocketchat", text, re.IGNORECASE):
        services_checked.append("rocketchat")
    if re.search(r"owncloud", text, re.IGNORECASE):
        services_checked.append("owncloud")
    if re.search(r"gitlab", text, re.IGNORECASE):
        services_checked.append("gitlab")
    if re.search(r"plane", text, re.IGNORECASE):
        services_checked.append("plane")
    if re.search(r"/workspace|open\(|os\.path\.exists|Path\(", text):
        services_checked.append("local_files_or_workspace")

    has_deterministic = bool(services_checked) or bool(
        re.search(r"checkpoint|grader|assert|==|isinstance|len\(", text)
    )
    if has_llm and (len(services_checked) > 0 or re.search(r"==|in\s+trajectory", text)):
        eval_mode = "hybrid_deterministic_and_llm"
    elif has_llm:
        eval_mode = "llm_judge_only"
    elif has_deterministic:
        eval_mode = "deterministic_only"
    else:
        eval_mode = "other"

    return {
        "eval_mode": eval_mode,
        "has_llm": has_llm,
        "has_trajectory_check": has_trajectory_check,
        "services_checked": services_checked,
    }


def analyze_repo(repo_dir: Path) -> dict[str, Any]:
    tac_tasks_dir = repo_dir / "data" / "the_agent_company_tasks_fn_with_group"
    tac_eval_dir = repo_dir / "data" / "tac_eval_scripts"
    matching_path = repo_dir / "data" / "task_fn_matching_v1_manual.json"
    azure_tasks_dir = repo_dir / "azure_tasks" / "tasks"
    azure_list_path = repo_dir / "azure_tasks" / "azure_task_list.txt"

    tac_md_files = sorted(p.stem for p in tac_tasks_dir.glob("*.md"))
    tac_eval_files = sorted(p.stem for p in tac_eval_dir.glob("*.py"))
    matching: dict[str, list[str]] = json.loads(matching_path.read_text(encoding="utf-8"))

    # Domain distribution by prefix before first '-'
    tac_domain_counts = Counter(name.split("-", 1)[0] for name in tac_md_files)

    # Server & tool count statistics for TAC tasks
    server_combo_counts: Counter[str] = Counter()
    server_count_dist: Counter[int] = Counter()
    server_presence_counts: Counter[str] = Counter()
    tool_counts: list[int] = []
    tool_count_buckets: Counter[str] = Counter()
    toolset_groups: dict[tuple[str, ...], list[str]] = defaultdict(list)

    for task_id in tac_md_files:
        tools = matching.get(task_id, [])
        tool_counts.append(len(tools))
        tool_count_buckets[bucket_tool_count(len(tools))] += 1
        servers = sorted({t.split("_", 1)[0] for t in tools})
        server_count_dist[len(servers)] += 1
        combo_key = "+".join(servers) if servers else "NONE"
        server_combo_counts[combo_key] += 1
        for s in servers:
            server_presence_counts[s] += 1
        toolset_groups[tuple(sorted(tools))].append(task_id)

    shared_toolsets = [
        {
            "task_count": len(tasks),
            "tools_count": len(toolset),
            "tools": list(toolset),
            "sample_tasks": tasks[:10],
            "all_tasks": tasks,
        }
        for toolset, tasks in sorted(
            toolset_groups.items(), key=lambda kv: (-len(kv[1]), kv[0])
        )
        if len(tasks) >= 2
    ]

    # Eval script analysis for TAC
    eval_mode_counts: Counter[str] = Counter()
    eval_service_counts: Counter[str] = Counter()
    trajectory_check_count = 0
    for task_id in tac_eval_files:
        epath = tac_eval_dir / f"{task_id}.py"
        info = classify_eval_script(epath.read_text(encoding="utf-8", errors="replace"))
        eval_mode_counts[info["eval_mode"]] += 1
        if info["has_trajectory_check"]:
            trajectory_check_count += 1
        for svc in info["services_checked"]:
            eval_service_counts[svc] += 1

    # Azure tasks analysis
    azure_task_names = [
        line.strip()
        for line in azure_list_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    azure_tool_counts: list[int] = []
    azure_subservices: Counter[str] = Counter()
    azure_eval_modes: Counter[str] = Counter()
    azure_task_details: dict[str, Any] = {}

    for tname in azure_task_names:
        tdir = azure_tasks_dir / tname
        gt_path = tdir / "gt_tools.json"
        eval_path = tdir / "evaluate.py"
        tools: list[str] = []
        if gt_path.exists():
            gt_obj = json.loads(gt_path.read_text(encoding="utf-8"))
            tools = gt_obj.get("tool_names", [])
        azure_tool_counts.append(len(tools))
        subsvcs = sorted(
            {
                t.split("_")[1] if t.startswith("azure_") and len(t.split("_")) > 1 else t.split("_")[0]
                for t in tools
            }
        )
        for s in subsvcs:
            azure_subservices[s] += 1
        eval_info = {"eval_mode": "missing"}
        if eval_path.exists():
            eval_info = classify_eval_script(eval_path.read_text(encoding="utf-8", errors="replace"))
            azure_eval_modes[eval_info["eval_mode"]] += 1
        azure_task_details[tname] = {
            "tool_count": len(tools),
            "tools": tools,
            "subservices": subsvcs,
            "eval_mode": eval_info["eval_mode"],
        }

    # Local 4-service MCP catalog extraction
    local_catalog = {
        "owncloud": extract_owncloud_tools(repo_dir),
        "plane": extract_plane_tools(repo_dir, matching),
        "gitlab": extract_gitlab_tools(repo_dir),
        "RocketChat": extract_rocketchat_tools(repo_dir),
    }

    all_local_tool_names = (
        set(local_catalog["owncloud"]["all_tools"])
        | set(local_catalog["plane"]["known_tools"])
        | set(local_catalog["gitlab"]["all_tools"])
        | set(local_catalog["RocketChat"]["all_tools"])
    )
    oracle_tools_used = {t for tools in matching.values() for t in tools}
    unmatched_oracle_tools = sorted(oracle_tools_used - all_local_tool_names)

    return {
        "repo_dir": "data/raw/the-mcp-company (or $MCP_BENCH_SRC)",
        "summary": {
            "total_tasks": len(tac_md_files) + len(azure_task_names),
            "tac_tasks_count": len(tac_md_files),
            "tac_eval_scripts_count": len(tac_eval_files),
            "tac_oracle_mapping_count": len(matching),
            "tac_md_vs_mapping_diff": {
                "in_md_not_mapping": sorted(set(tac_md_files) - set(matching.keys())),
                "in_mapping_not_md": sorted(set(matching.keys()) - set(tac_md_files)),
            },
            "azure_tasks_count": len(azure_task_names),
        },
        "tac_analysis": {
            "domain_counts": dict(sorted(tac_domain_counts.items(), key=lambda kv: (-kv[1], kv[0]))),
            "server_count_distribution": {
                str(k): v for k, v in sorted(server_count_dist.items())
            },
            "server_combination_counts": dict(
                sorted(server_combo_counts.items(), key=lambda kv: (-kv[1], kv[0]))
            ),
            "server_presence_counts": dict(
                sorted(server_presence_counts.items(), key=lambda kv: (-kv[1], kv[0]))
            ),
            "oracle_tool_count_stats": {
                "min": min(tool_counts),
                "max": max(tool_counts),
                "mean": round(statistics.mean(tool_counts), 2),
                "median": statistics.median(tool_counts),
                "buckets": dict(tool_count_buckets),
            },
            "shared_exact_oracle_toolsets_count": len(shared_toolsets),
            "tasks_in_shared_oracle_toolsets": sum(g["task_count"] for g in shared_toolsets),
            "shared_exact_oracle_toolsets": shared_toolsets,
            "eval_script_stats": {
                "eval_mode_counts": dict(eval_mode_counts),
                "trajectory_check_scripts": trajectory_check_count,
                "services_or_artifacts_checked": dict(
                    sorted(eval_service_counts.items(), key=lambda kv: (-kv[1], kv[0]))
                ),
            },
        },
        "azure_analysis": {
            "task_count": len(azure_task_names),
            "oracle_tool_count_stats": {
                "min": min(azure_tool_counts),
                "max": max(azure_tool_counts),
                "mean": round(statistics.mean(azure_tool_counts), 2),
                "median": statistics.median(azure_tool_counts),
            },
            "subservice_presence_counts": dict(
                sorted(azure_subservices.items(), key=lambda kv: (-kv[1], kv[0]))
            ),
            "eval_mode_counts": dict(azure_eval_modes),
            "tasks": azure_task_details,
        },
        "local_mcp_catalog": {
            "counts": {
                "owncloud": local_catalog["owncloud"]["total_count"],
                "plane_known": local_catalog["plane"]["known_tools_count"],
                "gitlab": local_catalog["gitlab"]["total_count"],
                "RocketChat": local_catalog["RocketChat"]["total_count"],
                "local_4_services_total_known": len(all_local_tool_names),
            },
            "oracle_tools_unique_used_in_tac": len(oracle_tools_used),
            "unmatched_oracle_tools": unmatched_oracle_tools,
            "services": local_catalog,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze TheMCPCompany benchmark assets.")
    parser.add_argument("--repo-dir", default=DEFAULT_REPO_DIR, help="Path to TheMCPCompany clone")
    parser.add_argument(
        "--output",
        default=str(REPO_ROOT / "data" / "interim" / "task_design" / "existing_task_stats.json"),
        help="Path to write JSON statistics",
    )
    args = parser.parse_args()

    repo_dir = Path(args.repo_dir)
    if not repo_dir.exists():
        raise FileNotFoundError(f"Repository directory does not exist: {repo_dir}")

    stats = analyze_repo(repo_dir)
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")

    s = stats["summary"]
    tac = stats["tac_analysis"]
    cat = stats["local_mcp_catalog"]["counts"]
    print(f"Wrote stats to {out_path}")
    print(
        f"Total tasks: {s['total_tasks']} "
        f"(TAC={s['tac_tasks_count']}, Azure={s['azure_tasks_count']})"
    )
    print(f"TAC server count dist: {tac['server_count_distribution']}")
    print(f"TAC top server combos: {list(tac['server_combination_counts'].items())[:8]}")
    print(
        f"Shared exact toolsets: {tac['shared_exact_oracle_toolsets_count']} groups covering "
        f"{tac['tasks_in_shared_oracle_toolsets']} / {s['tac_tasks_count']} TAC tasks"
    )
    print(f"TAC eval modes: {tac['eval_script_stats']['eval_mode_counts']}")
    print(f"Local 4-service tool counts: {cat}")
    print(
        f"Unmatched oracle tools: {len(stats['local_mcp_catalog']['unmatched_oracle_tools'])}"
    )


if __name__ == "__main__":
    main()
