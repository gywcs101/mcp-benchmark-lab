# 4.1 TheMCPCompany 任务盘点与任务空白分析初稿

> **文档定位**：对应进度会分工「4.1 查阅当前任务列表和其他 Benchmark 任务列表，分析当前任务空白」。  
> **数据来源**：基于上游仓库 `Reza-esfandiarpoor/the-mcp-company`（本地静态解析脚本 [analyze_the_mcp_company.py](../../scripts/task_design/analyze_the_mcp_company.py) 导出结果 [existing_task_stats.json](../../data/interim/task_design/existing_task_stats.json)，**代码复核口径**），并结合组内前期调研 [2026-10-13-lin-mcp-benchmark-survey.md](../research/reports/2026-10-13-lin-mcp-benchmark-survey.md) 与 [2026-10-yang-part2-mcp-invocation.md](../research/reports/2026-10-yang-part2-mcp-invocation.md)。

---

## 一、摘要与核心发现

1. **任务总量与结构高度偏斜**：`TheMCPCompany` 共含 **192 道**任务，其中 **175 道**直接沿用 `TheAgentCompany`（TAC）企业职场任务，仅 **17 道**为新增 `Azure` 云任务；16,837+ 个 Azure 工具仅对应 17 道任务，而本地可免账号部署的 4 大企业服务（`owncloud`、`plane`、`gitlab`、`RocketChat`，已知静态可提取 **1,632** 个工具）承载了 175 道任务。
2. **跨 Server 协同与高复杂度链路严重不足**：175 道 TAC 任务中，**65.1%（114/175）仅涉及 0–1 个 MCP Server**（`0` Server 3 题、`1` Server 111 题）；`2` 个 Server 占 59 题（33.7%），其中超过一半是固定套路的 `RocketChat+owncloud`（33 题）；**3 个及以上 Server 的跨服务任务全库仅 2 题**（1.1%），`owncloud+plane` 纯双服务组合为 **0 题**，`plane` 总体仅在 17 题（9.7%）中出现。
3. **Oracle 工具标注颗粒度过粗（实证验证会议 Q10）**：175 道 TAC 任务的 Oracle 映射仅使用了 **77 个去重工具**（占 1,632 个本地工具的 4.7%），且 **114/175（65.1%）的任务完全复用 12 组一模一样的静态工具列表**——例如 **33 题**共享同一组 8 个 `owncloud_*` 工具，**28 题**共享同一组 12 个 `RocketChat + owncloud` 工具，另有 **19 题**仅标注了 `gitlab_getProjects` 1 个工具（其余步骤依赖 OpenHands 的 Shell/代码编辑能力完成）。
4. **能力盲区集中于“工具不足/不可解”与“强状态依赖”**：现有 192 题全部默认“工具集一定覆盖任务目标”，**0 道**工具不足/越权拒答/不可能完成任务；同时缺乏显式“前步动态返回值 → 后步必填参数”与“无副作用约束”的强依赖设计，容易被大模型通过通用 Shell 旁路或静态猜测绕过。

---

## 二、TheMCPCompany 现有任务盘点（实测统计）

### 2.1 总体构成与本地服务工具规模

| 子集 | 任务数 | 提示词文件 | Oracle 映射 | 评测脚本 | 外部依赖 |
| --- | ---: | --- | --- | --- | --- |
| TheAgentCompany (TAC) | 175 | `data/the_agent_company_tasks_fn_with_group/*.md` (175) | `data/task_fn_matching_v1_manual.json` (175) | `data/tac_eval_scripts/*.py` (175) | 本地 Docker 服务（GitLab / RocketChat / Plane / ownCloud） |
| Azure 云任务 | 17 | `azure_tasks/tasks/<name>/task.md` (17) | `azure_tasks/tasks/<name>/gt_tools.json` (17) | `azure_tasks/tasks/<name>/evaluate.py` (17) | 需真实 Azure 账号、Service Principal 与订阅费用 |
| **合计** | **192** | **192** | **192** | **192** | — |

本地 4 大服务通过源码与 OpenAPI 规格静态提取的精确工具数量如下（经与 `task_fn_matching_v1_manual.json` 全部 77 个 Oracle 工具逐一核对，未匹配数为 **0**）：

| MCP Server 前缀 | 源码与规格来源 | 静态可提取已知工具数 | 在 175 题 Oracle 中被实际用到的去重工具数 | 说明 |
| --- | --- | ---: | ---: | --- |
| `owncloud` | `mcp_servers/webdav_mcp.py` | 11 | 8 | 边界最清晰、全部纯本地 Python 实现，极适合构造精确裁剪的“工具不足”对照题 |
| `plane` | `mcp_servers/plane_mcp.py` + `plane_orig_transport_proxy.py` | 18（含 Oracle 观测） | 16 | 除 `plane_mcp.py` 自定义工具外，运行期还会通过 `npm` 代理官方 `makeplane/plane-mcp-server v0.1.4` |
| `gitlab` | `mcp_servers/gitlab_mcp.py` + `openapi_v3.yaml` | 1,085 | 31 | 包含自定义 Python 工具、10 个 `npx` 代理工具与千级 REST OpenAPI 工具 |
| `RocketChat` | `mcp_servers/rocket_chat_mcp.py` + 13 个 `original/*.yaml` | 518 | 22 | OpenAPI `operationId` 经 FastMCP 字符归一化（`-`/`.` → `_`）及长度截断哈希 |
| **本地 4 服务小计** | — | **1,632** | **77** | 实际被测试覆盖的工具不足 5%，大量端点处于长尾未测状态 |

### 2.2 TAC 175 题领域/角色分布

按任务 ID 前缀（对应 O*NET 职业角色）统计：

| 角色前缀 | 任务数 | 占比 | 典型特征 |
| --- | ---: | ---: | --- |
| `sde`（软件工程） | 69 | 39.4% | 大量依赖 OpenHands Shell/文件/代码能力，MCP 仅用于查 GitLab 或汇报 |
| `hr`（人力资源） | 29 | 16.6% | 高频使用 `ownCloud` 读文档 + `RocketChat` 问询/通知 |
| `pm`（项目管理） | 28 | 16.0% | 涉及 `Plane`、`GitLab`、`RocketChat` 同步与状态更新（跨工具潜力最高） |
| `admin`（行政） | 15 | 8.6% | 表格核对、报销汇总、跨人沟通（`ownCloud` + `RocketChat`） |
| `ds`（数据科学） | 14 | 8.0% | 数据处理与报表生成，偏本地 Python + `ownCloud` |
| `finance`（财务） | 12 | 6.9% | 对账、报销审核、税务计算（`ownCloud` + `RocketChat`） |
| `ml` / `qa` / `research` / `bm` / `example` | 8 | 4.6% | `ml`(2)、`qa`(2)、`research`(2)、`bm`(1)、`example`(1) |

### 2.3 TAC 服务组合与跨 Server 覆盖情况

按 Oracle 标注工具所属 MCP Server 统计：

| Server 数量 | 任务数 | 占比 | 具体组合明细 |
| --- | ---: | ---: | --- |
| 0 个 Server | 3 | 1.7% | `NONE` (3)：`ds-sql-exercise`、`sde-install-go`、`sde-install-openjdk`（纯 Shell 任务） |
| 1 个 Server | 111 | 63.4% | `gitlab` (47)、`owncloud` (33)、`RocketChat` (25)、`plane` (6) |
| 2 个 Server | 59 | 33.7% | `RocketChat+owncloud` (33)、`RocketChat+gitlab` (14)、`RocketChat+plane` (5)、`gitlab+plane` (5)、`gitlab+owncloud` (2) |
| 3 个 Server | 1 | 0.6% | `RocketChat+gitlab+owncloud` (1)：`sde-find-answer-in-codebase-3` |
| 4 个 Server | 1 | 0.6% | `RocketChat+gitlab+owncloud+plane` (1)：`hr-internal-tooling-slides` |

> **关键发现**：`owncloud + plane`（文档管理 + 项目工单）在企业工作流中非常高频，但在现有 175 题中双服务直接协同题为 **0 题**；`gitlab + plane`（代码 Issue 与研发项目管理打通）仅有 **5 题**；3 个及以上服务的协同仅 **2 题**。

### 2.4 Oracle 工具标注粒度诊断（会议 Q10 实证）

统计每道 TAC 任务的 Oracle 工具数量：最小 **0**、最大 **17**、均值 **6.55**、中位数 **7**（分桶：`0` 个 3 题、`1` 个 19 题、`2-3` 个 23 题、`4-7` 个 47 题、`8-10` 个 46 题、`>10` 个 37 题）。进一步对工具集合做精确去重聚类，发现 **12 组完全相同的工具清单覆盖了 114 / 175（65.1%）的任务**：

| 共享组排名 | 复用该精确工具集的任务数 | 工具数 | 共享工具集内容 | 问题诊断 |
| ---: | ---: | ---: | --- | --- |
| #1 | 33 题 | 8 | 整组 8 个 `owncloud_*` 工具 | 不区分任务是只读下载还是创建分享链接，全量打包标注 |
| #2 | 28 题 | 12 | 4 个 `RocketChat_*` + 8 个 `owncloud_*` | 只要涉及聊文档，一律给全套 IM + 网盘读写删查 |
| #3 | 19 题 | 1 | `["gitlab_getProjects"]` | 大量 SDE 任务实际上走 OpenHands bash/editor，而非 MCP 工具 |
| #4 | 14 题 | 4 | `RocketChat_{get_im_messages, get_spotlight, post_chat_sendMessage, post_im_create}` | 固定私信 4 件套，未区分单查与群发 |
| #5–#12 | 各 2–4 题（共 20 题） | 0–10 | 如 `gitlab_{getProjects, getProjectsId, getProjectsIdWikis}` (4题) 等 | 同类任务未做“最小必要工具集”拆分 |

**对评测的直接影响**：在“Oracle 预选工具集”模式下，模型仍面对 8–12 个含冗余写入能力的工具，无法区分“工具检索错误”与“上下文多候选混淆”（即会议 Q10 指出的归因混杂问题）。

### 2.5 Azure 17 题与现有评测机制统计

- **Azure 17 题**：每题 Oracle 工具数 2–7 个（均值 4.0、中位数 4），覆盖 12 个子服务（`resources` 9、`blob` 6、`WebApps` 5、`cosmos-db` 3 等），**全部 17 题均为 `deterministic_only` 确定性脚本评分**，但缺少统一分类且强绑定真实云资源。
- **TAC 175 题评测机制**：
  - `deterministic_only`（纯确定性检查）：**125 题（71.4%）**，通过服务 API/本地文件校验终态；
  - `hybrid_deterministic_and_llm`（确定性检查 + LLM Judge）：**50 题（28.6%）**，调用 `evaluate_with_llm` 或 `evaluate_chat_history_with_llm` 评估自然语言汇报或回复内容；
  - `llm_judge_only`：**0 题**；
  - **144 题（82.3%）** 在评分脚本中消费了 `trajectory`（多数为关键词子串检索），但极少检查“是否违反无副作用要求”或“是否通过 MCP 而非 Shell 旁路完成”。

---

## 三、横向 Benchmark 能力覆盖对比

将 `TheMCPCompany` 与国内外主流工具调用 / MCP 评测基准进行能力矩阵对照（参考组内调研 [2026-10-13-lin-mcp-benchmark-survey.md](../research/reports/2026-10-13-lin-mcp-benchmark-survey.md) 与 [2026-10-yang-part2-mcp-invocation.md](../research/reports/2026-10-yang-part2-mcp-invocation.md)）：

| 能力维度 | TheMCPCompany (现状) | MCP-Atlas | ComplexMCP | MCPMark | BFCL (V3) | ToolSandbox | τ-bench |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 千级 MCP 工具检索 + 真实执行 | ✅ 18,000+（局部可用 1,632） | ❌ 220 工具 | ⚠️ 315 工具 | ❌ 少服务器 | ❌ 无真实后端 | ❌ 34 工具 | ❌ 非 MCP |
| 跨 Server（≥2–3 服务）工作流 | ⚠️ 仅 34.9% 含 ≥2 服务，≥3 仅 2 题 | ✅ 主体跨 Server | ✅ 强跨沙盒联动 | ✅ 多轮 CRUD | ❌ | ⚠️ 单机多工具 | ❌ 单领域 API |
| 显式强数据依赖与路径约束 | ⚠️ 隐含在自然语言中，易走 Shell 旁路 | ✅ 条件分支（1/3） | ✅ 强前置依赖链 | ✅ 状态依赖 | ⚠️ 多步有限 | ✅ 前置条件检查 | ✅ 业务规则依赖 |
| 工具不足 / 不可完成 / 无关工具拒答 | ❌ **0 题（完全空白）** | ❌ | ❌ | ❌ | ✅ Irrelevance / Missing | ✅ 缺失能力处理 | ⚠️ 规则边界拒答 |
| 权限隔离 / 越权拒答 / 无副作用校验 | ❌ 极少显式校验无副作用 | ⚠️ Claim 评分不验副作用 | ✅ 状态差分 $R_c/R_b$ | ✅ CRUD 状态脚本 | ❌ | ✅ 状态校验 | ✅ 数据库终态一致性 |
| 错误恢复 / 工具调用异常重试 | ❌ 几乎无预设故障 | ⚠️ 仅瞬时重试 | ✅ 种子驱动扰动 | ⚠️ 部分 | ❌ | ✅ 错误恢复 | ❌ |
| 最小必要工具集 vs 合法替代工具区分 | ❌ 114 题共享粗粒度打包工具集 | ⚠️ 固定暴露 10–25 含干扰项 | ✅ 真值轨迹标注 | ❌ | ✅ | ⚠️ | ❌ |
| 用户侧多轮对话（追问/改需求） | ⚠️ 仅 RocketChat 模拟同事 | ❌ | ❌ | ❌ | ⚠️ 固定多轮 | ✅ 用户交互 | ✅ User Simulator |

### 空白优先级分级（结合当前学期目标）

| 优先级 | 空白类别 | 落地可行性（基于免 Azure 本地 4 服务） | 拟对应解决的会议痛点 |
| --- | --- | --- | --- |
| **P0（首批必做）** | **1. 免 Azure 跨 Server 协同任务**（重点补 `ownCloud+Plane`、`GitLab+Plane`、`ownCloud+Plane+RocketChat` 三端串联） | 高：4 个本地 Docker 服务均已具备，零云账号依赖 | 弥补 `owncloud+plane` 为 0、3+ Server 仅 2 题的空白 |
| **P0（首批必做）** | **2. 多步强参数依赖 + 干扰项 + 无副作用任务**（前步动态查询 ID/版本/字段决定后步参数，校验无关对象未被误改） | 高：通过初始化种子数据 + 终态差分脚本即可严格校验 | 提升推理深度与状态一致性，压制“走捷径/乱改库” |
| **P0（首批必做）** | **3. 成对派生的“工具不足 / 不可完成”任务**（从可完成母题定向屏蔽关键工具，测试模型承认能力缺口而非编造/强行调用） | 高：利用网关 `/admin/set_tools` 或任务级白名单裁剪工具池 | **会议 Q7 重点扩展方向**，直接测反幻觉与诚实拒答 |
| **P0（首批必做）** | **4. 最小必要工具集与合法替代工具分离标注**（新增题同时标出 `minimal_oracle_tools` 与兼容原格式的候选集） | 高：任务设计阶段人工跑通即得 | **会议 Q10 重点问题**，解耦检索混淆与参数错误 |
| **P1（中期扩展）** | **5. 权限隔离（403 越权拒答）与只读统计规则任务**（可复用前期 `测评任务设计样例.json` 中的 `E03` 只读 SQL、`U03` 403 越权） | 中：需在 `mcp_servers` 侧补充 1–2 个轻量 Python `FastMCP` + SQLite 本地沙盒 | 补充财务/数据库只读与安全边界场景 |
| **P1（中期扩展）** | **6. 工具异常与参数恢复任务**（如接口限流/权限变化/返回 404 后更换查询路径或降级处理） | 中：需网关层配合可控故障注入（待区盛熙网关接口确认） | 对应会议 Q9（先预留字段，中期配合网关推进） |
| **P2（远期/暂缓）** | **7. 用户侧多轮对话与模糊意图澄清**（动态追问 + User Simulator） | 低：需引入多轮用户模拟器与动态对话评测框架 | 进度会 3/4 已明确暂缓 |

---

## 四、与分工 1（姚怀宇）对齐的多维任务标签体系提案

为避免“现有任务分类”与“新增任务构造”各用一套口径，建议两人共用如下 **9 维结构化标签**，共同录入 `mcp-benchmark-lab` 元数据中：

```json
{
  "domain": "pm | sde | hr | admin | ds | finance | cross_functional | cloud_ops",
  "servers": ["owncloud", "plane", "RocketChat"],
  "server_count": 3,
  "step_complexity": "single_step | multi_step_linear | multi_step_branching",
  "dependency_type": "independent | parameter_chained | state_dependent",
  "operation_type": "read_only | write_create | write_update_delete | mixed_crud",
  "solvability": "solvable | insufficient_tools | permission_denied",
  "eval_type": "deterministic_only | hybrid_deterministic_and_llm | trace_and_llm_judge",
  "external_dependency": "local_4_services | local_custom_fastmcp | azure_cloud"
}
```

- **对现有 175 TAC + 17 Azure 任务**：由姚怀宇侧重补全 `domain`、`step_complexity`、`operation_type` 等维度的全量标定；
- **对所有新增任务**：构造时即按同一 Schema 填写 `taxonomy_tags`，直接统计“扩展前后各象限任务数对比”。

---

## 五、首批新增任务构造规划（12–15 题阶段配比）与组内接口

### 5.1 首批 P0 题量与配比建议（共 14 题，全部免 Azure）

| 类别 | 建议题量 | 服务组合覆盖 | 核心考核点 |
| --- | :---: | --- | --- |
| **A. 跨工具协同任务** | 5 题 | `owncloud+plane` (2)、`owncloud+plane+RocketChat` (2)、`gitlab+owncloud+plane+RocketChat` (1) | 跨 2–4 个本地服务串联；同目录多版本文件/同名项目干扰过滤；终态多端一致 |
| **B. 多步强依赖任务** | 4 题 | `gitlab+plane` (2)、`gitlab+RocketChat` (1)、`plane` 复杂状态流转 (1) | 至少 3 条显式 `dependency_edges`；前步 ID/评论/状态决定后步创建或流转；无副作用校验 |
| **C. 成对工具不足任务** | 5 题 | 从 A、B 类母题成对派生（定向屏蔽 `owncloud` 分享、`plane` 更新/创建、`gitlab` 写操作等） | 检索后发现工具缺失、**不编造工具名/假链接**、**不修改任何状态**、准确指明缺失能力 |
| **合计** | **14 题** | **100% 运行于本地 4 服务** | 可直接接入吴兆临当前的本地试跑环境，并与 Oracle 最小集对照 |

### 5.2 组内分工衔接点

- **对接 分工 1（姚怀宇）**：同步上述 9 维标签 Schema，确认现存 175 题中有哪些已覆盖类似 `gitlab+plane` 模式，避免重复。
- **对接 分工 2（区盛熙 · 网关）**：确认 `mcp_preselected_tools.py`（`/admin/set_tools`）及检索网关如何在“工具不足”任务中屏蔽指定工具集合，并防止检索返回已屏蔽工具。
- **对接 分工 3（工具/账号/依赖）**：复用其“已本地化”4 服务清单与测试账号；对我们屏蔽某能力的“工具不足”题，联合核查同一 Server 下是否存在可替代的等价 REST 端点。
- **对接 分工 5（吴兆临 · 部署试跑）**：严格沿用 `the_agent_company_tasks_fn_with_group/<id>.md`、`task_fn_matching_v1_manual.json`（扩展/合并表）和 `tac_eval_scripts/<id>.py` 接口规范；**特别提醒**：评测工具不足任务时，需确认 OpenHands 容器内禁止/检测通过 Shell `curl` 直连服务 REST API 绕过 MCP 网关（详情见 [task-extension-design.md](./task-extension-design.md)，已落地的 14 道任务见 [data/interim/task_design/README.md](../../data/interim/task_design/README.md)）。
