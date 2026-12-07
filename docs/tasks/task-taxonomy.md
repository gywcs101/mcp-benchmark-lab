# 任务分类口径（待补全）

> 状态：草案，负责人 姚怀宇。本文暂只收录已验证的会议结论，具体维度定义以 `annotation-guidelines.md` 为准。

## 为什么要分类

TheMCPCompany 的任务集由两部分拼接：TheAgentCompany 175 条（按岗位/领域有粗略分组）+ Azure 17 条（原始只有 primitive / composite 二级分类，企业任务无分类）。2026-11-27 进度会上确认：**任务分类过于空白是当前重点**，扩展方向应落在任务难度、类型划分与新类型任务补充上。

## 已确定采用的三套分类法（同一任务集并行打标）

1. **任务领域**：按业务领域归类（已在 v3 标注中落地为 `domain` / `subdomain`）。
2. **任务调用复杂度**：以"一次工具调用"为判定单元，标注最简可行调用路径（下界），不合并 find→act。落地为 `complexity`：`single_call` / `independent_multi_call` / `sequential_dependent` / `unknown`。
3. **多维标注**：从不同角度给同一任务贴多个标签（`tags`），例如 `result_dependency`、`cross_service`、`state_modification`、`environment_state_dependency`、`batch_repetition`、`human_interaction`、`tool_discovery` 等。

## 当前缺口

- `review_status` 全为 `inferred`，尚无一条 `direct_verified`。
- `tool_discovery` 标签仅 1 条——**检索难度这一课题核心维度基本未被标注**，需要补充判定规则（例如：任务是否必须跨 server 检索、是否存在语义相近干扰工具）。
- 难度阶梯尚未建立：现有 `complexity` 只描述依赖结构，未纳入参数个数、服务跨度、对话轮数等难度因子。
- 缺失"不可能完成任务"（工具不足时应拒答）这一类，属于扩展方向。

## 待办

- [ ] 给出 `tool_discovery` 的可操作判定规则，并回标 192 条
- [ ] 设计难度分层（参数个数 / 服务跨度 / 依赖深度），与 `complexity` 解耦
- [ ] 与 `task-extension-design.md` 对齐新增任务的层级定义
