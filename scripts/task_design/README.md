# scripts/task_design/ — 新增任务分析、校验与导出脚本

维护模块：新增任务设计与构造（@triseven08）。

## 脚本清单

| 脚本 | 输入 | 默认输出 | 说明 |
| --- | --- | --- | --- |
| `analyze_the_mcp_company.py` | 上游 TheMCPCompany 源码（`$MCP_BENCH_SRC` 或 `data/raw/the-mcp-company/`，亦可用 `--repo-dir` 指定） | `data/interim/task_design/existing_task_stats.json` | 静态解析 192 条基线任务（175 TAC + 17 Azure）、Oracle 映射、评测脚本与本地 4 服务 MCP 工具清单（代码复核口径） |
| `validate_all_tasks.py` | `data/interim/task_design/` 下全部任务、`task_fn_matching_custom.json`、`existing_task_stats.json` | 标准输出校验报告（失败时返回非 0 退出码） | 校验目录完整性、9 维 `taxonomy_tags`、`paper_references`、真实工具名核对，并逐题运行 `eval.py --self-test` |
| `export_tasks_catalog.py` | `data/interim/task_design/tasks/` 与 `existing_task_stats.json` | `data/interim/task_design/custom_tasks_catalog.json` | 导出前端展示站点（`research-evidence-hub`）可直接渲染的结构化目录 JSON |

## 依赖安装与运行

```bash
pip install -r scripts/task_design/requirements.txt

# 1. 重新生成基线统计（需准备上游源码，不入库）
# macOS / Linux
export MCP_BENCH_SRC=/path/to/TheMCPCompany-src
# Windows PowerShell
$env:MCP_BENCH_SRC="D:\path\to\TheMCPCompany-src"
python scripts/task_design/analyze_the_mcp_company.py

# 2. 校验全部新增任务及评分脚本自测（无需上游源码）
python scripts/task_design/validate_all_tasks.py

# 3. 导出前端目录 JSON
python scripts/task_design/export_tasks_catalog.py
```

## 约束

- 不写入本机绝对路径：`existing_task_stats.json` 中的 `repo_dir` 字段固定记录占位说明（`data/raw/the-mcp-company (or $MCP_BENCH_SRC)`）。
- 不修改 `data/raw/` 与 `data/interim/task_annotation/`。
