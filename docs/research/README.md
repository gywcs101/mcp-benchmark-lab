# docs/research/ — 调研与会议归档

历史材料归档，**只读**。需要更新的结论写到 `docs/tasks/` 或当期双周报，不要直接改这里的原始文档。

> 冲突处理原则：一切以 [`baseline/2026-11-27-progress.pdf`](baseline/2026-11-27-progress.pdf) 为准。10 月的三份调研报告在选型上结论互不一致（分别推荐 Toolathlon / MCP-Atlas / TheMCPCompany），最终已收敛到 TheMCPCompany，旧报告的推荐**不再作为选型依据**。

## reports/ — 调研报告

| 文件 | 作者 | 时间 | 一句话结论 |
|---|---|---|---|
| [2026-10-13-lin-mcp-benchmark-survey.md](reports/2026-10-13-lin-mcp-benchmark-survey.md) | 林泽明 | 2026-10-13 | 盘点 33 个平台，当时推荐 Toolathlon（已被后续选型覆盖） |
| [2026-10-22-qu-mcp-benchmark-survey.md](reports/2026-10-22-qu-mcp-benchmark-survey.md) | 区盛熙 | 2026-10-22 | 严格满足"千级+检索+执行+多轮"的平台没有；工程最完整的是 MCP-Atlas |
| [2026-10-24-linhaoyang-mcp-benchmark-survey.docx](reports/2026-10-24-linhaoyang-mcp-benchmark-survey.docx) | 林昊洋 | 2026-10-24 | 唯一四段全通的是 TheMCPCompany（18,505 工具），LiveMCPBench 为第二基准线 |
| [2026-10-yao-application-scenarios.md](reports/2026-10-yao-application-scenarios.md) | 姚怀宇 | 2026-10 | 个人/企业缺少"海量工具"的实证；市场支持不等于自动装配能力 |
| [2026-10-yang-part2-mcp-invocation.md](reports/2026-10-yang-part2-mcp-invocation.md) | 杨弘安 | 2026-10 | Codex 源码级调用链 + 真机轨迹：GitHub 65 个可见工具只调用 2 个，定义 176,065 字符 |
| [2026-11-wu-agentarts-scenario.pdf](reports/2026-11-wu-agentarts-scenario.pdf) | 吴兆临 | 2026-11 | 开放平台指托管平台（华为云 AgentArts 类）；企业已有大量 API 需统一接入 |
| [2026-11-wu-agentarts-slides.pptx](reports/2026-11-wu-agentarts-slides.pptx) | 吴兆临 | 2026-11 | 三次组会分享的论文速读（MCP-Zero / 某 491 server 基准 / LiveMCPBench） |

## meetings/ — 会议记录

按录制顺序编号；原始转写稿，未做二次编辑。

| 文件 | 对应会议 | 关键内容 |
|---|---|---|
| [m01-kickoff.txt](meetings/m01-kickoff.txt) | 第 1 次（课题启动） | 定题、两条调研线、4:2 分工、8–10 次进度会节奏 |
| [m02a-progress.txt](meetings/m02a-progress.txt) | 第 2 次（上） | 各人首轮调研汇报：MCP Zero / 多 server 基准 / LiveMCPBench / 应用场景 |
| [m02b-progress.txt](meetings/m02b-progress.txt) | 第 2 次（下） | 任务选型收敛到 MCP Company 与 LiveMCPBench；澄清"多轮"含义 |
| [m03-direction-pivot.txt](meetings/m03-direction-pivot.txt) | 第 3 次 | **方向纠偏**：个人 Agent 平台 → 开放/托管平台（华为云 AgentArts），聚焦企业场景 |
| [m04-progress.txt](meetings/m04-progress.txt) | 第 4 次 | 各线进度：试跑 105→4、192 条分类、网关链路、5 道样板题、账号与依赖盘点 |

> 11.27 进度会（进度汇报 + 分工 + 第一学期目标）见 `baseline/2026-11-27-progress.pdf` 的「三、会议记录」。

## baseline/ — 权威基线

| 文件 | 内容 |
|---|---|
| [2026-11-27-progress.pdf](baseline/2026-11-27-progress.pdf) | **最新进度文档**：TheMCPCompany 调研结论、11.27 进度汇报与答疑、六人分工、第一学期目标 |
| [2026-09-course-research-requirements.md](baseline/2026-09-course-research-requirements.md) | 最初的课题调研需求（两条调研线的原始问题清单） |
