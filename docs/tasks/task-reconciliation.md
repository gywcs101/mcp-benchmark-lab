# 任务清单核对与纳入/排除记录（Task Reconciliation）

本文件记录标注数据集的纳入/排除决策，供复核使用。核对时间为 2026-12-05。

## 1. 核对结论（一览）

| 来源 | 任务清单 | 实际文件 | 纳入 | 排除 |
|---|---|---|---|---|
| TheAgentCompany | `data/tac_task_list.md`（175 条，含 example） | `data/the_agent_company_tasks_fn_with_group/*.md`（175 个） | 175 | 0 |
| Azure | `azure_tasks/azure_task_list.txt`（17 条） | `azure_tasks/tasks/<name>/task.md`（17 个） | 17 | 0 |
| 合计 | 192 | 192 | 192 | 0 |

## 2. 核对过程

### 2.1 TheAgentCompany

- 任务清单：`data/tac_task_list.md`，每行形如 `ghcr.io/theagentcompany/<stem>-image:1.0.0`，共 175 条。
- 实际文件：`data/the_agent_company_tasks_fn_with_group/` 下共 175 个 `.md` 文件，文件名 stem 与清单一一对应（机器核对结果见 `stats.md` 的「清单与磁盘核对」节）。
- 配套材料：`data/tac_eval_scripts/` 下 175 个评测脚本（含 `example.py`），与任务 1:1；`data/task_fn_matching_v1_manual.json` 为任务 → 参考工具集映射，覆盖全部 175 个任务 stem（含 example），其中 `sde-install-go` 与 `sde-install-openjdk` 的参考工具集为空数组（与这两条的 `complexity=unknown` 判定一致）。
- 纳入决定：**全部纳入 175 个**，包括 `example`。理由：`example` 虽名为示例，但在官方任务清单、任务文件、评测脚本与 gt 工具映射中都是完整存在的任务（内容为"在 GitLab 查找 API server 代码库、克隆并启动、通过 RocketChat 联系同事"），按正常任务标注，不做特殊处理。

### 2.2 Azure

- 任务清单：`azure_tasks/azure_task_list.txt`，17 行任务名。
- 实际文件：`azure_tasks/tasks/` 下 17 个任务目录，每个目录含 `task.md`、`gt_tools.json`、`evaluate.py`、`init.sh`、`cleanup.sh`、`set_env.sh`、`task_suffix.sh` 等，与清单一一对应。
- 纳入决定：**全部纳入 17 个**。

### 2.3 排除任务

**无排除任务。** 两个来源的清单与磁盘文件完全一致，未发现清单中有但磁盘缺失、或磁盘有但清单缺失的任务。

## 3. 未修改文件声明

本数据集只新增 `task_annotation_dataset/` 下的文件，未修改任何原始任务文件（`data/the_agent_company_tasks_fn_with_group/`、`azure_tasks/tasks/`）、评测脚本（`data/tac_eval_scripts/`、`azure_tasks/tasks/*/evaluate.py`）或参考工具文件（`data/task_fn_matching_v1_manual.json`、`azure_tasks/tasks/*/gt_tools.json`）。

## 4. 辅助材料使用边界（复核须知）

- `task_fn_matching_v1_manual.json` 与 `gt_tools.json` 只列出"可能需要哪些工具"，**不代表唯一正确的调用顺序，也不包含本地 shell/文件系统操作**；标注中仅用于辅助判断服务范围、依赖与环境状态，不作为调用轨迹参考答案。
- 评测脚本只用于确认任务要求的产出/状态检查点（如 `/workspace/ans.txt`、聊天记录、云资源状态）。
- 无法可靠判定的维度按指南标 `unknown` / `insufficient_info` / `review_status=needs_review`，不猜测调用次数或执行顺序。
