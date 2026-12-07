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
]

# 与 annotation_guidelines.md 保持一致（check_annotations.py 负责校验）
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


def row_of(rec):
    tags = rec.get("tags") or []
    ev = rec.get("evidence") or {}
    files = ev.get("files") or []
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
    }
    for col, h in enumerate(HEADERS, 1):
        ws.column_dimensions[get_column_letter(col)].width = widths[h]
    wrap_cols = {6, 8, 9, 10, 11}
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
