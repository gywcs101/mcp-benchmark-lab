# scripts/ — 脚本区

三个子目录按**脚本干什么**分，不按谁写得分。新增脚本先判断归属，再决定是否需要 `README.md` 说明输入输出。

| 目录 | 职责 | 典型脚本 |
|---|---|---|
| `annotation/` | 任务标注数据的校验、导出、合并 | `check_annotations.py`、`generate_xlsx.py` |
| `env/` | 环境与外部依赖可用性检查 | `check_env.py`、`ping_tools.sh`、账号/订阅可用性探测 |
| `benchmark/` | benchmark 部署、批量试跑、结果汇总 | 任务筛选、批量评测入口、结果聚合 |
| `task_design/` | 新增任务空白统计、14 题 schema/自测校验与前端目录导出 | `analyze_the_mcp_company.py`、`validate_all_tasks.py`、`export_tasks_catalog.py` |

## 通用要求

1. **可重跑**：同一输入必须得到同一输出；带随机性的要固定种子。
2. **不留副作用**：默认输出到 `data/interim/<模块名>/`，不要覆盖 `data/raw/` 或别人的结果。
3. **路径可配**：上游源码位置通过环境变量传入（如 `MCP_BENCH_SRC`），不要写死本机绝对路径。
4. **跑得出结论**：脚本结束要打印「处理了多少条 / 失败多少条 / 结果写在哪」。
5. **依赖显式**：新增依赖写进对应子目录的 `requirements.txt`，不要依赖全局环境。
