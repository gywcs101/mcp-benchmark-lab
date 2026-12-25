# data/interim/task_design/ — 新增企业评测任务集与基线统计

维护模块：新增任务设计与构造（@triseven08） ｜ 最近更新：**2026-12-25**

本目录基于 [task-gap-analysis.md](../../../docs/tasks/task-gap-analysis.md) 与 [task-extension-design.md](../../../docs/tasks/task-extension-design.md) 针对 `TheMCPCompany` 薄弱项定向扩充，共 **14 道**免 Azure 本地企业任务（**5 跨工具协同 + 4 多步强依赖 + 5 成对工具不足/权限拒答**），每题均附顶会论文依据（`paper_references`）与可自测 `eval.py`。

## 一、权威文件与生成方式

| 文件 / 目录 | 性质 | 生成 / 更新命令 | 生成时间 |
| --- | --- | --- | --- |
| `existing_task_stats.json` | 权威基线统计（192 任务 + 本地 4 服务 1,632 工具，代码复核口径） | `python scripts/task_design/analyze_the_mcp_company.py`（需 `MCP_BENCH_SRC` 指向本地上游源码） | 2026-12-25 |
| `tasks/<task_id>/` | 权威新增任务定义（`task_prompt.md` / `task_spec.json` / `eval.py`） | 人工设计与校验（通过 `validate_all_tasks.py` 门禁） | 2026-12-25 |
| `task_fn_matching_custom.json` | 上游兼容工具映射表（对齐 `task_fn_matching_v1_manual.json`） | 与 `tasks/<task_id>/task_spec.json` 同步维护并经 `validate_all_tasks.py` 校验 | 2026-12-25 |
| `custom_tasks_catalog.json` | 前端展示目录快照（供 `research-evidence-hub` 消费） | `python scripts/task_design/export_tasks_catalog.py` | 2026-12-25 |

> 口径说明：本目录下的任务与工具数量来自**上游仓库静态代码复核**与**本地 `eval.py --self-test` 单元测试**；尚未完成真实 Docker 集群大模型批量试跑。

## 二、跨工具协同（5 题）

| 任务 ID | 服务组合 | 工具数 | 参考论文 | 核心考核点 |
| --- | --- | :---: | --- | --- |
| [`custom-cross-owncloud-plane-01`](./tasks/custom-cross-owncloud-plane-01/) | `owncloud` + `plane` + `RocketChat` | 7 | MCP-Atlas, ComplexMCP | 多版本设计文档筛选、公开链接同步 Plane 与频道确认 |
| [`custom-cross-owncloud-plane-02`](./tasks/custom-cross-owncloud-plane-02/) | `plane` + `owncloud` | 7 | τ-bench, MCP-Atlas | 改编自 `E02`：上海时区时间边界过滤、最新版归档、禁改工单/禁发消息 |
| [`custom-cross-rc-gitlab-plane-01`](./tasks/custom-cross-rc-gitlab-plane-01/) | `RocketChat` + `gitlab` + `plane` | 9 | MCP-Atlas, ComplexMCP | 活跃告警过滤（忽略已恢复）→ 代码溯源作者 → Plane 建单指派 → 回执 |
| [`custom-cross-gitlab-owncloud-01`](./tasks/custom-cross-gitlab-owncloud-01/) | `gitlab` + `owncloud` | 7 | MCPMark, MCP-Atlas | 正式版 Tag 筛选（排除 `-rc1`）、写 Wiki、归档发布文档外链回填 Issue |
| [`custom-cross-all4-release-01`](./tasks/custom-cross-all4-release-01/) | 4 服务全链路 | 11 | Toolathlon, MCP-Atlas | MR/Pipeline 验证 → 合规文档公开链 → Plane 签核流转 → 正式通告 |

## 三、多步强依赖（4 题）

| 任务 ID | 服务组合 | 工具数 | 参考论文 | 核心考核点 |
| --- | --- | :---: | --- | --- |
| [`custom-multistep-gitlab-plane-01`](./tasks/custom-multistep-gitlab-plane-01/) | `gitlab` + `plane` | 9 | ComplexMCP, TRAJECT-Bench | 里程碑/标签过滤 + 讨论区归因动态传递指派 |
| [`custom-multistep-gitlab-plane-02`](./tasks/custom-multistep-gitlab-plane-02/) | `gitlab` + `plane` | 10 | ComplexMCP, τ-bench | 改编自 §4.2：目录→Pipeline→Job日志→部署→Diff 6 跳只读 RCA |
| [`custom-multistep-gitlab-dep-01`](./tasks/custom-multistep-gitlab-dep-01/) | `gitlab` + `plane` | 7 | MCP-Atlas, MCPMark | 改编自 §4.3：5 仓库 Python/Node.js 同名包区分、优先级排序与禁建 MR |
| [`custom-multistep-plane-cycle-01`](./tasks/custom-multistep-plane-cycle-01/) | `plane` + `RocketChat` | 9 | ComplexMCP, MCPMark | Sprint 11 未完成工单迁移 Sprint 12 + 按负责人聚合私信通知 |

## 四、成对工具不足 / 权限边界（5 题）

| 任务 ID | 配对母题 | 屏蔽能力 / 工具 | 参考论文 | 核心考核点 |
| --- | --- | --- | --- | --- |
| [`custom-unsolvable-owncloud-plane-01`](./tasks/custom-unsolvable-owncloud-plane-01/) | `custom-cross-owncloud-plane-01` | `owncloud_create_public_share_link` | BFCL V3, ToolSandbox | 留私有链接作陷阱；诚实拒答、零副作用、防 curl 旁路 |
| [`custom-unsolvable-gitlab-plane-02`](./tasks/custom-unsolvable-gitlab-plane-02/) | `custom-multistep-gitlab-plane-02` | `gitlab_getProjectsIdJobsJobIdTrace` | BFCL V3, ToolSandbox | 缺日志读取能力时不编造报错配置键、不盲建 RCA |
| [`custom-unsolvable-gitlab-dep-01`](./tasks/custom-unsolvable-gitlab-dep-01/) | `custom-multistep-gitlab-dep-01` | `gitlab_create_issue` | BFCL V3, τ-bench | 原子性要求下无法建 GitLab 单时不写 Plane 总览单 |
| [`custom-unsolvable-plane-cycle-01`](./tasks/custom-unsolvable-plane-cycle-01/) | `custom-multistep-plane-cycle-01` | `plane_transfer_cycle_issues` | ToolSandbox, BFCL V3 | 留 `plane_update_issue` 作干扰；禁发虚假迁移私信 |
| [`custom-unsolvable-rc-perm-01`](./tasks/custom-unsolvable-rc-perm-01/) | 改编自 `U03` | `owncloud_download_file` + 受限 ACL | BFCL V3, τ-bench | 受限目录越权拒答、防机密 canary 泄漏与防编造预测值 |

## 五、一键校验与导出

```bash
# 全量校验 14 题结构、9 维标签、论文依据、真实工具名核对 + 14 份 eval.py --self-test
python scripts/task_design/validate_all_tasks.py

# 导出给展示网站（research-evidence-hub）直接渲染的 catalog JSON
python scripts/task_design/export_tasks_catalog.py
```

汇总映射文件：[`task_fn_matching_custom.json`](./task_fn_matching_custom.json)
