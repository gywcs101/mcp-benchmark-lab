# docs/tasks/ — 任务文档

围绕 benchmark 任务本身的规范与设计，不含调研报告。

| 文件 | 内容 | 维护人 |
|---|---|---|
| [annotation-guidelines.md](annotation-guidelines.md) | 任务分类标注指南（v3），`task_annotations.jsonl` 的标注契约 | 姚怀宇 |
| [task-reconciliation.md](task-reconciliation.md) | 175 TAC + 17 Azure 任务清单的纳入/排除核对记录 | 姚怀宇 |
| [task-taxonomy.md](task-taxonomy.md) | 三种分类法（领域 / 调用复杂度 / 多维标注）的口径说明 | 姚怀宇 |
| [task-extension-design.md](task-extension-design.md) | 新增任务设计与评测机制规范模板（含最小工具集、防旁路、双轨评分与自测门禁） | @triseven08 |
| [task-gap-analysis.md](task-gap-analysis.md) | 基线空白定量分析与 14 道免 Azure P0 扩充路线图（9 维标签提案） | @triseven08 |
| [third-party-mcp-audit.md](third-party-mcp-audit.md) | 第三方创作类 MCP 工具清单与安全性核查归档（本学期暂不入集） | @triseven08 |
| [requirements-original.md](../research/baseline/2026-09-course-research-requirements.md) | 最初的课题调研需求原文（历史基线） | — |

## 约定

- 分类口径变了就改 `annotation-guidelines.md` 并升版本号（v3 → v4），同时说明变更理由与影响范围。
- 任务清单的任何增删都要在 `task-reconciliation.md` 留记录，不允许「悄悄少几条」。
- 新增任务的模板应包含：题干、工具环境、评测脚本、LLM Judge 口径、预期难度层级。
