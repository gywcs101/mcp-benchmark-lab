#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 task_annotations.jsonl 生成审阅用 Excel：task_annotations.xlsx。

用法:
    python generate_xlsx.py [jsonl路径] [xlsx输出路径]

默认输入: <repo>/data/interim/task_annotation/task_annotations.jsonl
默认输出: <repo>/data/interim/task_annotation/task_annotations.xlsx

依赖: openpyxl（未安装时会给出安装提示并退出码 2）。
本脚本只读取 JSONL，不维护任何独立的标注内容。
"""

import json
import sys
from pathlib import Path

# 本仓库根目录：scripts/annotation/generate_xlsx.py → parents[2]
ROOT = Path(__file__).resolve().parents[2]
DS_DIR = ROOT / "data" / "interim" / "task_annotation"
JSONL_PATH = DS_DIR / "task_annotations.jsonl"
XLSX_PATH = DS_DIR / "task_annotations.xlsx"

HEADERS = [
    "task_id", "source", "task_path", "domain", "subdomain", "complexity",
    "tags", "evidence_files", "evidence_notes", "direct_fields", "reason", "confidence", "review_status",
    "estimated_difficulty", "difficulty_score", "difficulty_factors", "difficulty_reason", "difficulty_confidence",
]

# v4：预估任务难度（docs/tasks/annotation-guidelines.md 第 8 节，由 check_annotations.py 校验）
DIFFICULTY_LEVELS = {
    "easy": "操作基本明确，探索和决策少，交付物容易验证",
    "medium": "需要一定的信息获取、参数确定、跨步骤协调或内容处理，但解决路径相对明确",
    "hard": "需要开放式设计或编码、较复杂的推理与环境探索，或需要反复调试和严格验证",
    "uncertain": "现有材料不足以可靠预估难度（不猜测）",
}
DIFFICULTY_FACTORS = {
    "planning_adaptation": "规划与适应：0 路径明确 / 1 需中间信息安排后续 / 2 需探索、比较方案或据反馈调整",
    "tool_parameter_burden": "工具选择与参数确定：0 明确 / 1 需提取转换部分关键参数 / 2 需辨别相似工具或较多动态参数",
    "reasoning_implementation": "核心推理与实现：0 常规 / 1 一定数据处理、计算或局部改码 / 2 开放式编码、复杂分析或未给实现方案",
    "verification_burden": "验证负担：0 单一明确检查 / 1 多个结果或约束 / 2 测试调试迭代、集成/性能验证或严格约束",
}

# 与 docs/tasks/annotation-guidelines.md 保持一致，由 check_annotations.py 校验
DOMAINS = {
    "collaboration_communication": "协作与沟通：聊天消息、会议安排、通知与信息分发、意见收集",
    "project_management": "项目管理：issue/backlog、里程碑/迭代、人员规划、状态同步",
    "software_engineering": "软件工程：代码、测试调试、CI/CD、仓库管理、开发环境",
    "data_analysis": "数据分析：表格、SQL/数据库、统计计算、图表与报表",
    "document_processing": "文档处理：PDF/Office、翻译、幻灯片、表单、内容提取",
    "human_resources": "人力资源：考勤、招聘/简历、薪酬、员工信息",
    "finance_accounting": "财务与会计：预算、报销/发票、税务、对账与报表",
    "cloud_infrastructure": "云基础设施：资源管理、备份、权限、部署、数据迁移",
    "research_ml": "研究与机器学习：论文、ML 建模、实验复现",
}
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
COMPLEXITY = {
    "single_call": "任务只需一个操作",
    "independent_multi_call": "多个操作，操作之间无结果依赖",
    "sequential_dependent": "多个操作，存在结果依赖的顺序调用",
    "unknown": "现有材料无法可靠判定操作数与依赖关系",
}
TAGS = {
    "information_retrieval": "需要查询/读取/搜索/定位信息或对象",
    "state_modification": "创建/修改/删除持久状态",
    "cross_service": "任务涉及 ≥2 个不同外部服务/系统（本地环境不计）",
    "tool_discovery": "需要先发现/定位工具、API、接口",
    "result_dependency": "操作间存在前序产出决定后续输入的依赖",
    "environment_state_dependency": "正确做法/输入依赖环境既有状态",
    "insufficient_info": "材料不足以可靠判定某些维度",
    "content_generation": "需要生成新内容（代码/文档/报告等）",
    "human_interaction": "需要与真人/NPC 对话",
    "batch_repetition": "对多个对象重复同类操作",
    "computation": "核心包含计算/推理",
}
CONFIDENCE = ["high", "medium", "low"]
REVIEW_STATUS = ["direct_verified", "inferred", "needs_review"]


def load_records(path: Path):
    records = []
    with open(path, encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError as e:
                print(f"[ERROR] {path} 第 {lineno} 行不是合法 JSON: {e}")
                sys.exit(1)
            records.append(rec)
    return records


def difficulty_score(factors):
    """四因素总分；uncertain/含 null 时返回 '—'。"""
    if not isinstance(factors, dict):
        return "—"
    vals = [factors.get(k) for k in DIFFICULTY_FACTORS]
    if all(isinstance(v, int) and not isinstance(v, bool) for v in vals):
        return str(sum(vals))
    return "—"


def difficulty_factor_text(factors):
    if not isinstance(factors, dict):
        return ""
    parts = []
    for k in DIFFICULTY_FACTORS:
        v = factors.get(k)
        parts.append(f"{k}={v}" if v is not None else f"{k}=null")
    return " | ".join(parts)


def row_of(rec):
    tags = rec.get("tags") or []
    ev = rec.get("evidence") or {}
    files = ev.get("files") or []
    factors = rec.get("difficulty_factors") or {}
    return [
        rec.get("task_id", ""),
        rec.get("source", ""),
        rec.get("task_path", ""),
        rec.get("domain", ""),
        rec.get("subdomain", "") or "",
        rec.get("complexity", ""),
        " | ".join(str(t) for t in tags),
        " | ".join(str(p) for p in files),
        ev.get("notes", "") or "",
        " | ".join(str(x) for x in (rec.get("direct_fields") or [])),
        rec.get("reason", "") or "",
        rec.get("confidence", ""),
        rec.get("review_status", ""),
        rec.get("estimated_difficulty", ""),
        difficulty_score(factors),
        difficulty_factor_text(factors),
        rec.get("difficulty_reason", "") or "",
        rec.get("difficulty_confidence", ""),
    ]


def main():
    args = sys.argv[1:]
    jsonl_path = Path(args[0]) if len(args) >= 1 else JSONL_PATH
    xlsx_path = Path(args[1]) if len(args) >= 2 else XLSX_PATH

    if not jsonl_path.exists():
        print(f"[ERROR] 找不到 {jsonl_path}，请先运行 check_annotations.py --build 生成 JSONL。")
        return 1

    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter
    except ImportError:
        print("[ERROR] 缺少 openpyxl，请先安装：pip install openpyxl")
        return 2

    records = load_records(jsonl_path)
    print(f"读取 {len(records)} 条标注记录")

    wb = Workbook()
    ws = wb.active
    ws.title = "annotations"

    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill("solid", fgColor="4472C4")
    for col, h in enumerate(HEADERS, 1):
        c = ws.cell(row=1, column=col, value=h)
        c.font = header_font
        c.fill = header_fill

    for rec in records:
        ws.append(row_of(rec))

    widths = {
        "task_id": 42, "source": 18, "task_path": 58, "domain": 26, "subdomain": 26,
        "complexity": 24, "tags": 46, "evidence_files": 56, "evidence_notes": 62,
        "direct_fields": 30, "reason": 62, "confidence": 11, "review_status": 15,
        "estimated_difficulty": 16, "difficulty_score": 14, "difficulty_factors": 56,
        "difficulty_reason": 62, "difficulty_confidence": 16,
    }
    for col, h in enumerate(HEADERS, 1):
        ws.column_dimensions[get_column_letter(col)].width = widths[h]
    wrap_cols = {6, 8, 9, 10, 11, 16, 17}
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            if cell.column in wrap_cols:
                cell.alignment = Alignment(wrap_text=True, vertical="top")

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(HEADERS))}{ws.max_row}"

    # 词汇表页：让审阅表自带类别定义
    ws2 = wb.create_sheet("vocabulary")
    vocab_header_font = Font(bold=True)
    ws2.append(["类别", "取值", "说明"])
    for c in ws2[1]:
        c.font = vocab_header_font
    for d, desc in DOMAINS.items():
        ws2.append(["domain", d, desc])
        for sd in SUBDOMAINS[d]:
            ws2.append(["subdomain", f"{d}/{sd}", ""])
    for v, desc in COMPLEXITY.items():
        ws2.append(["complexity", v, desc])
    for t, desc in TAGS.items():
        ws2.append(["tag", t, desc])
    for v in CONFIDENCE:
        ws2.append(["confidence", v, ""])
    for v in REVIEW_STATUS:
        ws2.append(["review_status", v, ""])
    for v, desc in DIFFICULTY_LEVELS.items():
        ws2.append(["estimated_difficulty", v, desc])
    for f, desc in DIFFICULTY_FACTORS.items():
        ws2.append(["difficulty_factor", f, desc])
    for v in CONFIDENCE:
        ws2.append(["difficulty_confidence", v, ""])
    ws2.column_dimensions["A"].width = 16
    ws2.column_dimensions["B"].width = 40
    ws2.column_dimensions["C"].width = 72
    ws2.freeze_panes = "A2"

    xlsx_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(xlsx_path)
    print(f"已生成 {xlsx_path}（{len(records)} 行标注 + 词汇表页）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
