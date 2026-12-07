#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验 task_annotations.jsonl（权威标注数据），并输出统计报告 stats.md。

用法:
    python check_annotations.py --build     # 先把 fragments/*.jsonl 合并成 task_annotations.jsonl
    python check_annotations.py             # 只校验 + 统计

校验内容:
  1. JSONL 每行可解析、字段齐全、键顺序固定、task_id 全局唯一、格式与 source/task_path 一致
  2. 任务覆盖完整：与上游 benchmark 的 data/tac_task_list.md、azure_tasks/azure_task_list.txt 及磁盘文件三方核对
  3. domain/subdomain/complexity/tags/confidence/review_status 都在预定义集合内
  4. 标注不变式（指南第 6 节）：复杂度等级与 tags 的一致性、needs_review 与 insufficient_info 成对
  5. 核对上游 task_path 文件是否存在；evidence.files 首位是任务文件本身
  6. gt 工具覆盖：TAC 任务是否在 task_fn_matching_v1_manual.json 中有条目；Azure 任务是否有 gt_tools.json
  7. task_annotations.xlsx 与 JSONL 行数/任务集合一致；v4 难度列存在且取值一致
  8. v4 预估任务难度：取值合法、四因素为 0/1/2（uncertain 可为 null）、等级与四因素映射一致、
     uncertain 至少一个因素为 null、difficulty_reason 非空、difficulty_confidence 合法
  9. 输出覆盖率、难度分布与复核案例等统计到 data/interim/task_annotation/stats.md

路径约定（相对本仓库根目录）:
  数据集  data/interim/task_annotation/
  上游源  data/raw/the-mcp-company/（或用环境变量 MCP_BENCH_SRC 指定任意位置）
  未找到上游源码时跳过上游核对，统计写入 stats.partial.md。

退出码: 0 = 全部通过; 1 = 存在错误(ERROR); 警告(WARN)不导致失败。
"""

import json
import os
import re
import sys
from pathlib import Path

# 本仓库根目录：scripts/annotation/check_annotations.py → parents[2]
REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"

# 标注数据集（本仓库内，入库）
DS_DIR = DATA_DIR / "interim" / "task_annotation"
JSONL_PATH = DS_DIR / "task_annotations.jsonl"
XLSX_PATH = DS_DIR / "task_annotations.xlsx"
FRAG_DIR = DS_DIR / "fragments"
STATS_PATH = DS_DIR / "stats.md"

# 上游 benchmark 源码（不入库）：默认 data/raw/the-mcp-company/，可用环境变量覆盖
BENCH_SRC = Path(os.environ.get("MCP_BENCH_SRC") or (DATA_DIR / "raw" / "the-mcp-company")).resolve()
BENCH_READY = BENCH_SRC.exists()
TAC_TASK_DIR = BENCH_SRC / "data" / "the_agent_company_tasks_fn_with_group"
TAC_LIST = BENCH_SRC / "data" / "tac_task_list.md"
TAC_GT_TOOLS = BENCH_SRC / "data" / "task_fn_matching_v1_manual.json"
AZURE_TASKS_DIR = BENCH_SRC / "azure_tasks" / "tasks"
AZURE_LIST = BENCH_SRC / "azure_tasks" / "azure_task_list.txt"

# ---- 与 docs/tasks/annotation-guidelines.md 一致的词汇表 ----
FIELDS = ["task_id", "source", "task_path", "domain", "subdomain", "complexity",
          "tags", "evidence", "direct_fields", "reason", "confidence", "review_status",
          "estimated_difficulty", "difficulty_factors", "difficulty_reason", "difficulty_confidence"]
SOURCES = ["the_agent_company", "azure"]
DOMAINS = [
    "collaboration_communication", "project_management", "software_engineering",
    "data_analysis", "document_processing", "human_resources", "finance_accounting",
    "cloud_infrastructure", "research_ml",
]
SUBDOMAINS = {
    "collaboration_communication": ["chat_messaging", "meeting_coordination", "information_distribution", "feedback_collection"],
    "project_management": ["issue_tracking", "planning_scheduling", "resource_coordination", "status_sync"],
    "software_engineering": ["code_implementation", "testing_debugging", "devops_ci", "repository_management", "dev_environment", "code_search_understanding"],
    "data_analysis": ["spreadsheet_processing", "database_query", "statistical_analysis", "visualization_reporting"],
    "document_processing": ["document_editing", "translation", "slides_presentation", "pdf_processing", "form_processing"],
    "human_resources": ["attendance", "recruitment_resume", "compensation", "employee_records", "employee_communication"],
    "finance_accounting": ["budgeting", "reimbursement_invoice", "tax_compliance", "reconciliation_reporting"],
    "cloud_infrastructure": ["resource_management", "backup_disaster_recovery", "identity_access", "app_deployment", "data_migration"],
    "research_ml": ["literature_analysis", "ml_modeling", "experiment_reproduction"],
}
COMPLEXITIES = ["single_call", "independent_multi_call", "sequential_dependent", "unknown"]
TAGS = [
    "information_retrieval", "state_modification", "cross_service", "tool_discovery",
    "result_dependency", "environment_state_dependency", "insufficient_info",
    "content_generation", "human_interaction", "batch_repetition", "computation",
]
CONFIDENCES = ["high", "medium", "low"]
REVIEW_STATUSES = ["direct_verified", "inferred", "needs_review"]

# ---- v4：预估任务难度（docs/tasks/annotation-guidelines.md 第 8 节） ----
DIFFICULTIES = ["easy", "medium", "hard", "uncertain"]
DIFFICULTY_FACTORS = ["planning_adaptation", "tool_parameter_burden",
                      "reasoning_implementation", "verification_burden"]
DIFFICULTY_REASON_MAX = 300

errors, warns = [], []


def expected_difficulty(factors):
    """按指南 8.4 的映射规则由四因素推出等级；factors 为 {因素: 0/1/2}。"""
    total = sum(factors[k] for k in DIFFICULTY_FACTORS)
    if factors["reasoning_implementation"] == 2:
        return "hard"
    if total >= 6:
        return "hard"
    if factors["planning_adaptation"] == 2 and (
            factors["tool_parameter_burden"] >= 1 or factors["verification_burden"] >= 1):
        return "hard"
    if 3 <= total <= 5:
        return "medium"
    return "easy"


def difficulty_total(factors):
    """四因素总分；含 null 时返回 None。"""
    if not isinstance(factors, dict):
        return None
    vals = [factors.get(k) for k in DIFFICULTY_FACTORS]
    if all(isinstance(v, int) and not isinstance(v, bool) for v in vals):
        return sum(vals)
    return None


def check_difficulty(label, rec):
    """校验 v4 难度字段；返回总分（uncertain/缺字段时为 None）。"""
    level = rec.get("estimated_difficulty")
    if level not in DIFFICULTIES:
        err(f"{label}: estimated_difficulty 非法: {level!r}")
    factors = rec.get("difficulty_factors")
    if not isinstance(factors, dict):
        err(f"{label}: difficulty_factors 必须是对象")
        factors = {}
    else:
        missing = [k for k in DIFFICULTY_FACTORS if k not in factors]
        extra = [k for k in factors if k not in DIFFICULTY_FACTORS]
        if missing:
            err(f"{label}: difficulty_factors 缺因素 {missing}")
        if extra:
            err(f"{label}: difficulty_factors 含多余因素 {extra}")
    has_null = False
    for k in DIFFICULTY_FACTORS:
        v = factors.get(k)
        if v is None:
            has_null = True
            if level != "uncertain":
                err(f"{label}: {k}=null 只允许用于 estimated_difficulty=uncertain")
        elif not isinstance(v, int) or isinstance(v, bool) or v not in (0, 1, 2):
            err(f"{label}: {k} 必须是 0/1/2 或 null，实际 {v!r}")
    reason = rec.get("difficulty_reason")
    if not isinstance(reason, str) or not reason.strip():
        err(f"{label}: difficulty_reason 不能为空")
    elif len(reason) > DIFFICULTY_REASON_MAX:
        err(f"{label}: difficulty_reason 超过 {DIFFICULTY_REASON_MAX} 字（{len(reason)}）")
    if rec.get("difficulty_confidence") not in CONFIDENCES:
        err(f"{label}: difficulty_confidence 非法: {rec.get('difficulty_confidence')!r}")

    total = difficulty_total(factors)
    if level == "uncertain":
        if not has_null:
            err(f"{label}: estimated_difficulty=uncertain 必须至少有一个因素为 null")
    elif level in ("easy", "medium", "hard") and total is not None:
        exp = expected_difficulty(factors)
        if exp != level:
            err(f"{label}: 等级映射不一致（总分 {total} / 因素 {factors} → {exp}，实际 {level}）")
    return total


def err(msg):
    errors.append(msg)
    print(f"[ERROR] {msg}")


def warn(msg):
    warns.append(msg)
    print(f"[WARN] {msg}")


def load_jsonl(path: Path):
    records = []
    with open(path, encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError as e:
                err(f"{path.name} 第 {lineno} 行不是合法 JSON: {e}")
                continue
            records.append((lineno, rec))
    return records


# ---------------- 构建：fragments -> task_annotations.jsonl ----------------
def build_jsonl():
    if not FRAG_DIR.exists():
        err(f"fragments 目录不存在: {FRAG_DIR}")
        return False
    frag_files = sorted(FRAG_DIR.glob("*.jsonl"))
    if not frag_files:
        err(f"fragments 目录为空: {FRAG_DIR}")
        return False
    records = []
    for fp in frag_files:
        for lineno, rec in load_jsonl(fp):
            rec["_frag"] = f"{fp.name}:{lineno}"
            records.append(rec)
    seen = set()
    dupes = []
    for rec in records:
        tid = rec.get("task_id")
        if tid in seen:
            dupes.append(tid)
        seen.add(tid)
    if dupes:
        err(f"fragments 中存在重复 task_id: {sorted(set(dupes))}")
        return False
    records.sort(key=lambda r: (r.get("source", ""), r.get("task_id", "")))
    out_lines = []
    ok = True
    for rec in records:
        frag = rec.pop("_frag", "?")
        missing = [k for k in FIELDS if k not in rec]
        extra = [k for k in rec if k not in FIELDS]
        if missing:
            err(f"{frag}: 缺少字段 {missing}")
            ok = False
        if extra:
            err(f"{frag}: 出现未定义字段 {extra}")
            ok = False
        if not ok:
            continue
        out_lines.append(json.dumps({k: rec[k] for k in FIELDS}, ensure_ascii=False))
    if not ok:
        return False
    JSONL_PATH.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    print(f"[build] 合并 {len(frag_files)} 个 fragment，共 {len(out_lines)} 条记录 -> {JSONL_PATH}")
    return True


# ---------------- 覆盖核对 ----------------
def expected_tasks():
    """返回 (expected: set[task_id], 清单与磁盘核对信息列表)。"""
    info = []
    expected = set()

    # TAC 清单
    stems_from_list, stems_from_disk = [], []
    if TAC_LIST.exists():
        for line in TAC_LIST.read_text(encoding="utf-8").splitlines():
            m = re.search(r"theagentcompany/([A-Za-z0-9\-_]+)-image:1\.0\.0", line)
            if m:
                stems_from_list.append(m.group(1))
    if TAC_TASK_DIR.exists():
        stems_from_disk = sorted(p.stem for p in TAC_TASK_DIR.glob("*.md"))
    for s in sorted(set(stems_from_list) - set(stems_from_disk)):
        info.append(f"TAC: 清单有但磁盘无任务文件: {s}")
    for s in sorted(set(stems_from_disk) - set(stems_from_list)):
        info.append(f"TAC: 磁盘有但清单无: {s}")
    expected.update(f"tac:{s}" for s in stems_from_list)
    info.append(f"TAC: 清单 {len(set(stems_from_list))} 个 / 磁盘 {len(set(stems_from_disk))} 个")

    # Azure 清单
    names_from_list, names_from_disk = [], []
    if AZURE_LIST.exists():
        names_from_list = [l.strip() for l in AZURE_LIST.read_text(encoding="utf-8").splitlines() if l.strip()]
    if AZURE_TASKS_DIR.exists():
        names_from_disk = sorted(p.parent.name for p in AZURE_TASKS_DIR.glob("*/task.md"))
    for n in sorted(set(names_from_list) - set(names_from_disk)):
        info.append(f"Azure: 清单有但磁盘无任务目录: {n}")
    for n in sorted(set(names_from_disk) - set(names_from_list)):
        info.append(f"Azure: 磁盘有但清单无: {n}")
    expected.update(f"azure:{n}" for n in names_from_list)
    info.append(f"Azure: 清单 {len(set(names_from_list))} 个 / 磁盘 {len(set(names_from_disk))} 个")

    return expected, info


def load_gt_tools_map():
    if not TAC_GT_TOOLS.exists():
        return {}
    with open(TAC_GT_TOOLS, encoding="utf-8") as f:
        return json.load(f)


# ---------------- 主校验 ----------------
def check_records(records):
    seen = set()
    for lineno, rec in records:
        tid = rec.get("task_id")
        label = f"{tid or f'第{lineno}行'}"
        if tid in seen:
            err(f"{label}: task_id 重复")
        seen.add(tid)

        # 字段
        missing = [k for k in FIELDS if k not in rec]
        if missing:
            err(f"{label}: 缺少字段 {missing}")
        extra = [k for k in rec if k not in FIELDS]
        if extra:
            warn(f"{label}: 存在未定义字段 {extra}")
        if missing:
            continue

        # 类型
        if not isinstance(rec["tags"], list):
            err(f"{label}: tags 必须是数组")
            continue

        # task_id / source / task_path 一致性
        if rec["source"] not in SOURCES:
            err(f"{label}: source 非法: {rec['source']}")
        m = re.match(r"^(tac|azure):(.+)$", tid)
        if not m:
            err(f"{label}: task_id 格式非法（应为 tac:<stem> 或 azure:<name>）")
        else:
            prefix, stem = m.group(1), m.group(2)
            want_prefix = "tac" if rec["source"] == "the_agent_company" else "azure"
            if prefix != want_prefix:
                err(f"{label}: task_id 前缀与 source 不一致")
            want_path = (
                f"data/the_agent_company_tasks_fn_with_group/{stem}.md"
                if prefix == "tac"
                else f"azure_tasks/tasks/{stem}/task.md"
            )
            if rec["task_path"] != want_path:
                err(f"{label}: task_path 应为 {want_path}，实际 {rec['task_path']}")
            if BENCH_READY and not (BENCH_SRC / rec["task_path"]).exists():
                err(f"{label}: task_path 文件不存在: {rec['task_path']}")

        # 词汇表
        if rec["domain"] not in DOMAINS:
            err(f"{label}: domain 非法: {rec['domain']}")
        sub = rec.get("subdomain", "")
        if sub and (rec["domain"] not in SUBDOMAINS or sub not in SUBDOMAINS.get(rec["domain"], [])):
            err(f"{label}: subdomain 非法（不属于该 domain）: {sub}")
        if rec["complexity"] not in COMPLEXITIES:
            err(f"{label}: complexity 非法: {rec['complexity']}")
        bad_tags = [t for t in rec["tags"] if t not in TAGS]
        if bad_tags:
            err(f"{label}: 标签不在预定义集合内: {bad_tags}")
        if rec["confidence"] not in CONFIDENCES:
            err(f"{label}: confidence 非法: {rec['confidence']}")
        if rec["review_status"] not in REVIEW_STATUSES:
            err(f"{label}: review_status 非法: {rec['review_status']}")

        # 不变式（v2：复杂度只描述依赖结构，cross_service 与复杂度无联动约束）
        cpx, tags, status = rec["complexity"], set(rec["tags"]), rec["review_status"]
        if cpx == "sequential_dependent" and "result_dependency" not in tags:
            err(f"{label}: complexity=sequential_dependent 必须含 result_dependency 标签")
        if cpx in ("single_call", "independent_multi_call") and "result_dependency" in tags:
            err(f"{label}: complexity={cpx} 不应含 result_dependency 标签")
        if cpx == "unknown" and "insufficient_info" not in tags:
            err(f"{label}: complexity=unknown 必须含 insufficient_info 标签")
        if ("insufficient_info" in tags) != (status == "needs_review"):
            err(f"{label}: insufficient_info 标签与 review_status=needs_review 必须成对出现")

        # evidence
        ev = rec.get("evidence")
        if not isinstance(ev, dict) or not isinstance(ev.get("files"), list) or not isinstance(ev.get("notes"), str):
            err(f"{label}: evidence 必须为 {{files:[...], notes:'...'}}")
        else:
            files = ev["files"]
            if not files or files[0] != rec["task_path"]:
                err(f"{label}: evidence.files 首位必须是任务文件本身")
            for fp in files:
                if BENCH_READY and not (BENCH_SRC / fp).exists():
                    warn(f"{label}: evidence 引用的文件不存在: {fp}")
        if not rec.get("reason"):
            warn(f"{label}: reason 为空")

        # direct_fields
        df = rec.get("direct_fields")
        if not isinstance(df, list):
            err(f"{label}: direct_fields 必须是数组")
        else:
            allowed_df = set(DOMAINS) | set(TAGS) | {"domain", "subdomain", "complexity"}
            bad_df = [x for x in df if x not in allowed_df]
            if bad_df:
                warn(f"{label}: direct_fields 含未知取值 {bad_df}")
            if rec["review_status"] == "direct_verified" and not df:
                warn(f"{label}: review_status=direct_verified 但 direct_fields 为空")

        # v4 难度字段（estimated_difficulty / difficulty_factors / difficulty_reason / difficulty_confidence）
        check_difficulty(label, rec)

    return seen


def check_coverage(records, expected):
    annotated = {rec.get("task_id") for _, rec in records}
    missing = expected - annotated
    extra = annotated - expected
    if missing:
        err(f"覆盖不全，缺少 {len(missing)} 个任务: {sorted(missing)}")
    if extra:
        err(f"存在清单外任务 {len(extra)} 个: {sorted(extra)}")
    return missing, extra


def check_xlsx(records):
    try:
        from openpyxl import load_workbook
    except ImportError:
        warn("未安装 openpyxl，跳过 XLSX 与 JSONL 一致性检查")
        return
    if not XLSX_PATH.exists():
        err(f"缺少 {XLSX_PATH}，请运行 generate_xlsx.py")
        return
    wb = load_workbook(XLSX_PATH, read_only=True)
    ws = wb["annotations"]
    rows = list(ws.iter_rows(min_row=1, values_only=True))
    if not rows:
        err("XLSX 为空")
        return
    header = [str(h) if h is not None else "" for h in rows[0]]
    data_rows = [r for r in rows[1:] if r and r[0]]
    jsonl_ids = {rec.get("task_id") for _, rec in records}
    xlsx_ids = {r[0] for r in data_rows}
    if len(data_rows) != len(records):
        err(f"XLSX 数据行数 {len(data_rows)} 与 JSONL 行数 {len(records)} 不一致")
    else:
        print(f"[OK] XLSX 行数与 JSONL 一致（{len(data_rows)} 行）")
    if xlsx_ids != jsonl_ids:
        err(f"XLSX 与 JSONL 的 task_id 集合不一致（仅 XLSX: {sorted(xlsx_ids - jsonl_ids)[:5]}；仅 JSONL: {sorted(jsonl_ids - xlsx_ids)[:5]}）")

    # v4：审阅表必须展示新字段，且内容与 JSONL 一致
    new_cols = ["estimated_difficulty", "difficulty_score", "difficulty_factors",
                "difficulty_reason", "difficulty_confidence"]
    missing_cols = [c for c in new_cols if c not in header]
    if missing_cols:
        err(f"XLSX 缺少难度列 {missing_cols}，请更新 generate_xlsx.py 并重新生成")
        return
    idx_level = header.index("estimated_difficulty")
    idx_conf = header.index("difficulty_confidence")
    by_id = {rec.get("task_id"): rec for _, rec in records}
    mismatches = []
    for row in data_rows:
        rec = by_id.get(row[0])
        if rec is None:
            continue
        if rec.get("estimated_difficulty") != row[idx_level]:
            mismatches.append(f"{row[0]} 等级")
        if rec.get("difficulty_confidence") != row[idx_conf]:
            mismatches.append(f"{row[0]} 难度置信度")
    if mismatches:
        err(f"XLSX 难度列与 JSONL 不一致: {mismatches[:10]}")
    else:
        print("[OK] XLSX 难度列与 JSONL 一致")


def check_gt_tools(records):
    tac_map = load_gt_tools_map()
    no_gt = []
    for _, rec in records:
        tid = rec["task_id"]
        if tid.startswith("tac:"):
            stem = tid[4:]
            if stem not in tac_map:
                no_gt.append(tid)
        else:
            name = tid[6:]
            if not (AZURE_TASKS_DIR / name / "gt_tools.json").exists():
                no_gt.append(tid)
    if no_gt:
        warn(f"以下任务没有 gt 工具参考: {sorted(no_gt)}")
    return no_gt


def make_stats(records, expected, missing, extra, no_gt, coverage_info):
    from collections import Counter, defaultdict

    by_source = Counter(rec.get("source") for _, rec in records)
    by_domain = Counter(rec.get("domain") for _, rec in records)
    by_subdomain = Counter(f"{rec.get('domain')}/{rec.get('subdomain')}" for _, rec in records if rec.get("subdomain"))
    by_cpx = Counter(rec.get("complexity") for _, rec in records)
    by_status = Counter(rec.get("review_status") for _, rec in records)
    by_conf = Counter(rec.get("confidence") for _, rec in records)
    by_tag = Counter()
    for _, rec in records:
        by_tag.update(rec.get("tags", []))

    # ---- v4 难度统计 ----
    by_diff = Counter(rec.get("estimated_difficulty") for _, rec in records)
    by_diff_conf = Counter(rec.get("difficulty_confidence") for _, rec in records)
    by_diff_source = defaultdict(Counter)
    by_diff_domain = defaultdict(Counter)
    by_diff_cpx = defaultdict(Counter)
    factor_dists = {k: Counter() for k in DIFFICULTY_FACTORS}
    by_total = Counter()
    uncertain_cases, low_conf_cases = [], []
    single_non_easy, seq_easy, boundary_cases = [], [], []
    for _, rec in records:
        tid = rec.get("task_id")
        lvl = rec.get("estimated_difficulty")
        by_diff_source[rec.get("source")][lvl] += 1
        by_diff_domain[rec.get("domain")][lvl] += 1
        by_diff_cpx[rec.get("complexity")][lvl] += 1
        factors = rec.get("difficulty_factors") if isinstance(rec.get("difficulty_factors"), dict) else {}
        for k in DIFFICULTY_FACTORS:
            v = factors.get(k)
            factor_dists[k]["null" if v is None else v] += 1
        total = difficulty_total(factors)
        if total is not None:
            by_total[total] += 1
        if lvl == "uncertain":
            uncertain_cases.append(tid)
        if rec.get("difficulty_confidence") == "low":
            low_conf_cases.append(f"{tid}（{lvl}）")
        if rec.get("complexity") == "single_call" and lvl in ("medium", "hard", "uncertain"):
            single_non_easy.append(f"{tid}（{lvl}）")
        if rec.get("complexity") == "sequential_dependent" and lvl == "easy":
            seq_easy.append(tid)
        # 等级边界案例：easy 总分=2；medium 总分=3 或 5；hard 但总分<6（由 r=2 / p=2 条件触发）
        if total is not None and lvl != "uncertain":
            if (lvl == "easy" and total == 2) or (lvl == "medium" and total in (3, 5)) or (
                    lvl == "hard" and total < 6):
                trigger = []
                if factors.get("reasoning_implementation") == 2:
                    trigger.append("r=2")
                if total >= 6:
                    trigger.append("总分>=6")
                if factors.get("planning_adaptation") == 2 and (
                        (factors.get("tool_parameter_burden") or 0) >= 1
                        or (factors.get("verification_burden") or 0) >= 1):
                    trigger.append("p=2且他项>=1")
                why = "、".join(trigger) if trigger else "常规映射"
                boundary_cases.append(f"{tid}（{lvl}，总分 {total}，{why}）")

    unknown_cpx = [rec.get("task_id") for _, rec in records if rec.get("complexity") == "unknown"]
    needs_review = [rec.get("task_id") for _, rec in records if rec.get("review_status") == "needs_review"]

    confusing = defaultdict(list)
    for _, rec in records:
        tags = set(rec.get("tags", []))
        cpx = rec.get("complexity")
        if "cross_service" in tags:
            confusing["带 cross_service 标签（涉及≥2个外部服务）"].append(rec.get("task_id"))
        if "batch_repetition" in tags:
            confusing["批量重复任务"].append(rec.get("task_id"))
        if "environment_state_dependency" in tags:
            confusing["依赖环境既有状态"].append(rec.get("task_id"))
    # 岗位前缀与领域的错位示例（前缀是岗位，领域按内容）
    prefix_domain_shift = []
    for _, rec in records:
        tid = rec.get("task_id", "")
        stem = tid.split(":", 1)[1] if ":" in tid else ""
        prefix = stem.split("-", 1)[0]
        typical = {
            "admin": "collaboration_communication", "pm": "project_management", "sde": "software_engineering",
            "hr": "human_resources", "finance": "finance_accounting", "ds": "data_analysis",
            "ml": "research_ml", "research": "research_ml", "bm": "human_resources", "qa": "project_management",
        }
        if prefix in typical and typical[prefix] != rec.get("domain"):
            prefix_domain_shift.append(f"{tid} ({prefix} → {rec.get('domain')}/{rec.get('subdomain')})")

    lines = []
    lines.append("# 标注数据统计（由 check_annotations.py 自动生成，请勿手改）\n")
    lines.append("")
    lines.append("> 复杂度口径：一次工具调用 = 一次对外部服务工具（MCP/API）的调用，或一次 Agent 发起的 shell 命令执行；分布为最简可行调用路径（下界、推断），非对 Agent 实际调用轨迹的测量。")
    lines.append("> 难度口径：`estimated_difficulty` 是任务**开始前**的预估难度（按指南第 8 节四因素 0/1/2 映射），不是 Agent 实际成功率，也不是 `complexity` 的别名；分布未经过实际执行验证。")
    lines.append(f"- 总记录数: {len(records)}（TAC {by_source.get('the_agent_company', 0)} + Azure {by_source.get('azure', 0)}）")
    lines.append(f"- 未覆盖任务: {len(missing)} 个" + (f": {sorted(missing)}" if missing else ""))
    if extra:
        lines.append(f"- 清单外任务: {len(extra)} 个: {sorted(extra)}")
    lines.append(f"- complexity=unknown: {len(unknown_cpx)} 个" + (f": {sorted(unknown_cpx)}" if unknown_cpx else ""))
    lines.append(f"- review_status=needs_review: {len(needs_review)} 个" + (f": {sorted(needs_review)}" if needs_review else ""))
    lines.append(f"- estimated_difficulty: " + " / ".join(f"{lvl} {by_diff.get(lvl, 0)}" for lvl in DIFFICULTIES))
    lines.append(f"- 无 gt 工具参考: {len(no_gt)} 个" + (f": {sorted(no_gt)}" if no_gt else ""))

    lines.append("\n## 领域分布")
    for d, n in by_domain.most_common():
        lines.append(f"- {d}: {n}")
    lines.append("\n## 复杂度分布")
    for c, n in by_cpx.most_common():
        lines.append(f"- {c}: {n}")
    lines.append("\n## 复核状态分布")
    for s, n in by_status.most_common():
        lines.append(f"- {s}: {n}")
    lines.append("\n## 置信度分布")
    for c, n in by_conf.most_common():
        lines.append(f"- {c}: {n}")
    lines.append("\n## 标签分布")
    for t, n in by_tag.most_common():
        lines.append(f"- {t}: {n}")

    # ---- v4 难度统计输出 ----
    lines.append("\n## 预估任务难度分布（estimated_difficulty）")
    for lvl in DIFFICULTIES:
        n = by_diff.get(lvl, 0)
        if n:
            lines.append(f"- {lvl}: {n}")
    lines.append("\n## 难度因素分布（0/1/2/null）")
    for k in DIFFICULTY_FACTORS:
        dist = factor_dists[k]
        parts = ", ".join(f"{v}: {dist.get(v, 0)}" for v in (0, 1, 2, "null") if dist.get(v, 0))
        lines.append(f"- {k}: {parts}")
    lines.append("\n## 难度总分分布（仅四因素均为整数的记录）")
    for t in sorted(by_total):
        lines.append(f"- 总分 {t}: {by_total[t]}")
    lines.append("\n## 难度置信度分布（difficulty_confidence）")
    for c in CONFIDENCES:
        n = by_diff_conf.get(c, 0)
        if n:
            lines.append(f"- {c}: {n}")
    lines.append("\n## 按来源 × 难度")
    for s in SOURCES:
        if s not in by_diff_source:
            continue
        c = by_diff_source[s]
        parts = ", ".join(f"{lvl} {c.get(lvl, 0)}" for lvl in DIFFICULTIES)
        lines.append(f"- {s}（{sum(c.values())}）: {parts}")
    lines.append("\n## 按领域 × 难度")
    for d in DOMAINS:
        if d not in by_diff_domain:
            continue
        c = by_diff_domain[d]
        parts = ", ".join(f"{lvl} {c.get(lvl, 0)}" for lvl in DIFFICULTIES)
        lines.append(f"- {d}（{sum(c.values())}）: {parts}")
    lines.append("\n## 按现有 complexity × 难度（仅为交叉分布，不构成映射约束）")
    for cpx in COMPLEXITIES:
        if cpx not in by_diff_cpx:
            continue
        c = by_diff_cpx[cpx]
        parts = ", ".join(f"{lvl} {c.get(lvl, 0)}" for lvl in DIFFICULTIES)
        lines.append(f"- {cpx}（{sum(c.values())}）: {parts}")

    lines.append("\n## 容易混淆的案例（供人工复核重点看）")
    lines.append("")
    if unknown_cpx:
        lines.append("### complexity=unknown")
        lines.extend(f"- {t}" for t in sorted(unknown_cpx))
        lines.append("")
    if needs_review:
        lines.append("### review_status=needs_review")
        lines.extend(f"- {t}" for t in sorted(needs_review))
        lines.append("")
    if prefix_domain_shift:
        lines.append("### 岗位前缀与领域不一致（前缀是岗位不是领域，此处按内容归类）")
        lines.extend(f"- {t}" for t in sorted(prefix_domain_shift))
        lines.append("")
    for key in ["带 cross_service 标签（涉及≥2个外部服务）", "批量重复任务", "依赖环境既有状态"]:
        items = sorted(confusing.get(key, []))
        if items:
            lines.append(f"### {key}（{len(items)} 个）")
            lines.extend(f"- {t}" for t in items)
            lines.append("")
    lines.append("\n## 难度复核重点（自动筛选，供人工复核）")
    lines.append("")
    if uncertain_cases:
        lines.append("### estimated_difficulty=uncertain（需确认材料确实不足）")
        lines.extend(f"- {t}" for t in sorted(uncertain_cases))
        lines.append("")
    if low_conf_cases:
        lines.append("### difficulty_confidence=low")
        lines.extend(f"- {t}" for t in sorted(low_conf_cases))
        lines.append("")
    if single_non_easy:
        lines.append("### 单次调用但难度非 easy（检查是否被 complexity 机械带偏）")
        lines.extend(f"- {t}" for t in sorted(single_non_easy))
        lines.append("")
    if seq_easy:
        lines.append("### 顺序依赖但难度 easy（多次调用但操作常规明确）")
        lines.extend(f"- {t}" for t in sorted(seq_easy))
        lines.append("")
    if boundary_cases:
        lines.append(f"### 等级边界案例（{len(boundary_cases)} 个：easy 总分=2 / medium 总分=3 或 5 / hard 总分<6）")
        lines.extend(f"- {t}" for t in sorted(boundary_cases))
        lines.append("")
    lines.append("> 说明：`estimated_difficulty` 是任务开始前的预估难度（按指南第 8 节四因素映射），**不是** Agent 实际成功率，也不是 `complexity` 的别名；上述分布未经过实际执行验证。")

    lines.append("\n## 清单与磁盘核对")
    for i in coverage_info:
        lines.append(f"- {i}")

    # 未找到上游源码时不覆盖权威 stats.md（其「清单与磁盘核对」节无法重算），另写 partial
    stats_path = STATS_PATH if BENCH_READY else DS_DIR / "stats.partial.md"
    stats_path.write_text("\n".join(lines), encoding="utf-8")
    if BENCH_READY:
        print(f"[stats] 已写入 {stats_path}")
    else:
        print(f"[stats] 未做覆盖核对，统计写入 {stats_path}（{STATS_PATH.name} 保持不变）")
    return lines


def main():
    do_build = "--build" in sys.argv
    if do_build:
        if not build_jsonl():
            print("构建失败，终止。")
            return 1
        print("[build] 构建完成，开始校验。")

    if not JSONL_PATH.exists():
        err(f"找不到 {JSONL_PATH}")
        return 1

    records = load_jsonl(JSONL_PATH)
    if not records:
        err("JSONL 为空")
        return 1

    if BENCH_READY:
        print(f"[info] 上游 benchmark 源码: {BENCH_SRC}")
    else:
        print(f"[WARN] 未找到上游 benchmark 源码: {BENCH_SRC}")
        print("       仅校验数据集自身，跳过任务清单/磁盘/gt 工具核对。")
        print("       如需完整校验，把源码 clone 到该目录，或设置 MCP_BENCH_SRC。")

    seen = check_records(records)
    if BENCH_READY:
        expected, coverage_info = expected_tasks()
        missing, extra = check_coverage(records, expected)
        no_gt = check_gt_tools(records)
    else:
        expected, coverage_info, missing, extra, no_gt = set(), ["（跳过）未找到上游 benchmark 源码"], [], [], []
    check_xlsx(records)
    make_stats(records, expected, missing, extra, no_gt, coverage_info)

    n_rec = len({rec.get("task_id") for _, rec in records})
    diff_counts = {}
    for _, rec in records:
        k = rec.get("estimated_difficulty")
        diff_counts[k] = diff_counts.get(k, 0) + 1
    print(f"\n=== 校验汇总 ===")
    print(f"记录数: {len(records)}（唯一 task_id: {n_rec}）; 预期任务: {len(expected)}; 未覆盖: {len(missing)}")
    print("难度分布: " + " / ".join(f"{lvl} {diff_counts.get(lvl, 0)}" for lvl in DIFFICULTIES))
    print(f"错误: {len(errors)}; 警告: {len(warns)}")
    if errors:
        return 1
    print("[OK] 全部校验通过。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
