# 海量工具场景下「模型调用 MCP 工具能力」测评 Benchmark 调研报告

> 调研范围：截至 2026-10-22 公开可见的 MCP 相关 benchmark / 评测平台（arXiv 预印本、会议论文、企业 leaderboard、工业界博客）
> 判定标准源自会议纪要的六条要求：①千级工具库 ②检索而非全量上下文 ③以 MCP 为核心 ④覆盖真实调用与多轮 ⑤评测对象是模型 ⑥映射真实 agent 平台流程

---

## 0. 结论先行（TL;DR）

1. **严格同时满足"千级工具库 + 检索器 + 真实执行 + 多轮"的平台，目前公开可见的基本没有。** 现有工作普遍在其中一个维度上妥协：工具库大的不执行（MCP-Zero，2,797 工具），执行的工具库小（MCP-Atlas 220 工具、LiveMCPBench 527 工具、MCP-Universe 133 工具），工具库真正到万级的只有 TheMCPCompany（18,000+）。
2. **唯二在"工具库规模"上站得住的是**：
   - **TheMCPCompany**（arXiv:2510.19286）：18,000+ 工具，做了 `ground-truth 工具` vs `tool retrieval` vs `browser agent` 三组对照，是**唯一在万级工具库上同时做检索与真实执行**的工作；但工具来自"真实服务 REST API 直包"，与 MCP 市场的工具粒度不完全一致，且任务是企业流程型，多轮性未被明确量化。
   - **MCPToolBench++**（arXiv:2508.07575）：从市场收集了 **4,000+ MCP server**，但最终只精选 **87 个工具 / 1,509 条合成样例**进入 benchmark —— 海量语料被浪费了，这是最明显的"可补位"缺口。
3. **综合工程完整度最先进、最适合作为基线扩展的是 MCP-Atlas**（arXiv:2602.00933，Scale AI，2026）：1,000 任务 / 36 个真实 MCP server / Docker 容器化 / 每任务受控工具暴露（10–25 个含干扰项）/ claim-level 评分 / 11 类失败诊断 / 公开 leaderboard。**它的最大缺陷正是工具库只有 220 个**——把它的 harness 与评分体系接到一个千级工具库上，就是最直接的扩展方向。
4. **在"检索为什么失败"这件事上分析最深的是 ComplexMCP**（arXiv:2605.10787，2026）：明确对比 full-context / RAG / Iterative RAG，给出"工具检索饱和"这一瓶颈，并有人类基线 93.61% vs 最佳模型 55.31%。
5. **一个被全行业忽略的缺口：几乎所有 benchmark 的"多轮"都只是"单任务内多步工具调用"，没有"用户侧多轮对话"**（追问、指代、需求变更、上下文延续）。τ-bench 那类 user simulator 只在客服域做过，MCP 域几乎空白。这是最值得课题切入的扩展点。

---

## 1. 判定框架：把课题要求拆成 7 个可核验维度

| 编号 | 维度 | 判定口径 |
|---|---|---|
| D1 | 工具库规模 | 可用 MCP 工具数是否达千级（≥1,000） |
| D2 | 检索而非直给 | agent 是否必须先检索/发现工具，而不是把全部 schema 塞进上下文 |
| D3 | MCP 为核心 | 工具以 MCP server / MCP tool 形式组织（非裸 API、非 skills） |
| D4a | 单任务多步调用 | 一个任务内是否需多次工具调用、且上一轮输出作为下一轮输入 |
| D4b | 用户侧多轮对话 | 是否存在真实的多轮 user turn（追问/指代/改需求） |
| D5 | 评测对象是模型 | 是否把模型放进去评"检索对不对、调得对不对、规划好不好、结果对不对" |
| D6 | 映射真实 agent 平台 | 流程是否复刻"本地装了很多 MCP server → 先检索 → 再装配调用" |

---

## 2. 候选全景对比表

> 表中"工具数"指**评测时实际可用的工具总量**（不是后台收集量）。"符合度"按 D1–D6 综合给出，★ 越多越贴合课题。

| 平台 | 出处 | 工具 / 服务器 | 任务数 | D2 检索 | D3 真实 MCP 执行 | D4a 多步 | D4b 用户多轮 | 评分方式 | 符合度 |
|---|---|---|---|---|---|---|---|---|---|
| **TheMCPCompany** | arXiv:2510.19286 (2025-10) | **18,000+** 工具 | 未公开（沿用 TheAgentCompany 175 任务 + Azure 任务） | ✅ oracle vs retrieval 对照 | ✅ 真实 REST API 封装的 MCP server | ✅（OpenHands agent loop） | ❌ | 任务成功率 + 成本 | ★★★★☆ |
| **MCPToolBench++** | arXiv:2508.07575 (蚂蚁) | 收集 4,000+ server，**实测仅 87 工具** | 1,509（LLM 合成） | ⚠️ 提出需 Tool Dispatcher，未落地 | ✅ 真实调用 Pass@1 | ⚠️ 多步链 2–10，但多为独立链 | ❌ | AST / AST-DAG / Pass@1 | ★★☆☆☆ |
| **LiveMCPBench** | arXiv:2508.01780 (中科院软件所, KDD 2026) | 527 工具 / 70 server | 95 | ✅ 分层检索（server→tool） | ✅ Docker 内真实执行 | ✅ | ❌ | LLM-as-Judge（Key Points） | ★★★★☆ |
| **MCP-Atlas** | arXiv:2602.00933 (Scale AI, 2026) | 220 工具 / **36 个真实 server** | **1,000**（500 公开 + 500 私有） | ✅ 每任务暴露 10–25 个（含 5–10 干扰项） | ✅ Docker 真实 server | ✅ 3–6 次调用，1/3 含条件分支 | ❌ | claim-level（0.75 覆盖阈值） | ★★★★☆ |
| **DynamicMCPBench** | arXiv:2607.20531 (EMNLP 2026) | 工具数未公开 / **121 server** | **750**（15 类 × 50） | ⚠️ 未明确 | ✅ Live server | ✅ 工具链越长掉得越狠 | ❌ | **effect checkpoints + pass³** | ★★★☆☆ |
| **ComplexMCP** | arXiv:2605.10787 (阿里, 2026) | 315 工具 / 15 server（7 有状态沙盒） | 47（人工标注真值轨迹） | ✅ 对比 full-context / RAG / Iterative RAG | ✅ 种子驱动沙盒 | ✅ 平均 11 轮，最难 >60 次调用 | ❌ | 状态差分（Rc / Rb） | ★★★★☆ |
| **MCP-Universe** | arXiv:2508.14704 | 133 工具 / 11 server | 231 | ❌ 默认只连任务相关 server | ✅ 真实 live server | ✅ GPT-5 平均 8.22 步 | ❌ | execution-based（84 个评估器） | ★★★☆☆ |
| **MCP-Bench** | arXiv:2508.20453 (Accenture, ICLR 2026) | 250 工具 / 28 live server | 摘要未披露 | ✅ 模糊指令、不给工具名 | ✅ live server | ✅ 多跳轨迹 | ❌ | 工具级 / 轨迹级 / 任务级三层 | ★★★☆☆ |
| **MCPMark** | arXiv:2509.24002 | 未披露 | 127 | ❌ | ✅ | ✅✅ **16.2 轮 / 17.4 次调用** | ❌ | 程序化验证脚本（CRUD） | ★★★☆☆ |
| **MCP-Persona** | arXiv:2606.02470 (ICML 2026) | 12 server（Slack / 小红书 / Instagram / 飞书等） | 173 | ❌ | ⚠️ LLM 合成的 Python 模拟器 | ✅ | ❌ | Acc / SR-0.8 / Exec-Acc | ★★☆☆☆ |
| **MCP-AgentBench** | arXiv:2509.09734 | 188 工具 / 33 server | 600 | ❌ | ✅ | ⚠️ 6 类交互复杂度 | ❌ | MCP-Eval（结果导向） | ★★☆☆☆ |
| **MCP-RADAR** | arXiv:2505.16700 | 真工具 + 高保真模拟 | 507 | ⚠️ | ⚠️ 混合 | ✅ | ❌ | 答案正确性 / 操作准确性 / 资源效率 / 调用轮数 | ★★☆☆☆ |
| **MCPEval** | arXiv:2507.12806 (Salesforce) | 77 工具 / 12 server | 676（合成） | ❌ | ⚠️ | ⚠️ | ❌ | 自动生成 + 深度评估 | ★★☆☆☆ |
| **MCPWorld** | arXiv:2506.07672 | 白盒 App 加 MCP | 201 | ❌ | ✅（含 GUI 混合） | ✅ | ❌ | 动态代码插桩 | ★☆☆☆☆ |
| **OSWorld-MCP** | arXiv:2510.24563 | 158 工具 / 7 个桌面应用 | — | ❌ | ✅（GUI 环境内） | ✅ | ❌ | 任务成功率 | ★☆☆☆☆ |
| **MCP-Zero** | arXiv:2506.01056 | **2,797 工具 / 308 server** | 非 benchmark（检索数据集） | ✅✅ 分层语义路由 | ❌ **不执行** | ⚠️ 迭代检索，无执行反馈 | ❌ | 检索准确率 / token 消耗 | ★★☆☆☆（反例） |
| **Toolathlon**（对照） | arXiv:2510.25726 (ICLR 2026, HKUST) | 604 工具 / 32 应用（多数基于 MCP server） | 108 | ❌ 未说明 | ✅ | ✅✅ 平均 ~20 轮 | ❌ | 专用验证脚本 | ★★★☆☆（非纯 MCP） |

---

## 3. 逐平台深挖

### 3.1 TheMCPCompany（工具规模天花板，最接近"海量"）— arXiv:2510.19286

- **工具来源与代表性**：把真实世界服务的 **REST API 直接封装成 MCP server**，累计 **18,000+ 工具**。环境分两类：① TheAgentCompany 的 Docker 化服务（GitLab、Plane、RocketChat、ownCloud 等）；② **Microsoft Azure 的真实云 API**（Cosmos DB、RBAC 策略等，需自建 Azure 账号与 service principal）。
  - **代表性判断**：真实度高（真服务、真副作用），但"一个 REST endpoint = 一个工具"的粒度与 MCP 市场里"一个 server 提供若干语义完整工具"的分布不同，**工具粒度偏细、偏同质**，会系统性放大检索难度。
- **挑选原则**：没有"挑"，是**全覆盖**——服务有多少 API 就有多少工具。
- **任务构造**：沿用 **TheAgentCompany 的 175 个职场任务**（CMU，参考 O*NET 职业数据库，覆盖 SDE/HR/PM/Admin/DS/Finance 六类角色，checkpoint 制评分）+ 新增 Azure 运维类任务。每个任务**人工标注 ground-truth 工具**。
- **检索与执行**：三组对照 —— `ground-truth 工具（oracle）` / `tool retrieval` / `browser-based agent`。执行通过 **OpenHands** 框架跑。
- **结果**：GPT-5 在 retrieval 下接近 oracle 表现；小模型无法从检索中获益；所有模型 retrieval ≥ browser agent；**越复杂的企业环境掉得越狠**。
- **缺陷 / 可扩展**：
  1. 论文公开摘要与 README **未披露任务总数与 server 数**，可复现性存疑；
  2. 评测的是 **agent（OpenHands）而非裸模型**（违反 D5）；
  3. Azure 任务需要真实云账号与费用，第三方难以复现；
  4. 没有用户侧多轮（D4b）。

### 3.2 MCP-Atlas（工程最完整、最适合当基线）— arXiv:2602.00933，Scale AI

- **工具来源**：**36 个生产级真实 MCP server / 220 个工具**，分 5 桶：
  - ENV-BASIC：brave_search、ddg_search、exa、weather、google-maps、fetch
  - ENV-ANALYTICS：mongodb、airtable、calculator
  - ENV-PRODUCTIVITY：filesystem、notion、slack、google-workspace、arxiv、pubmed
  - ENV-FINANCIAL：twelvedata、alchemy
  - ENV-CODING：git、github、mcp-code-executor、cli-mcp-server、e2b-server
  - **挑选原则**：真实可用 + 领域覆盖 + 能构成跨 server 工作流。
- **任务构造**：**1,000 条人类专家撰写并核验**的自然语言任务（500 公开 / 500 私有防刷榜）。设计三原则：必须靠工具才能答、时间无关、结果无歧义。每任务 **3–6 次工具调用**，绝大多数需跨 server 编排，**约 1/3 含条件分支**（后一步依赖前一步输出）。典型任务："查 Microsoft 1986 年 IPO 价格，再查 Apple / Amazon / Google 的 IPO 价，算最低比最高低多少百分比"。
- **检索设计（关键）**：**prompt 不指定 server、不指定工具、不指定参数**；每任务只暴露 **10–25 个工具**（3–7 个目标工具 + 5–10 个从同 server 采样的语义相近干扰项），强制做工具发现。
- **评测平台搭建**：**Docker 容器化跑真实 MCP server**（非 mock），有状态工具（数据库/文件/文档）预设固定种子数据以保证时间无关；2026 年 4 月更新后把 20 轮上限改为 **100 次工具调用预算**，并加了瞬时错误重试。
- **评分**：**claim-level rubric**——把答案拆成原子事实声明，按覆盖率打分，默认阈值 0.75；允许"走不同工具路径但拿到同样事实"得分。配 11 类诊断分类法。
- **结果**：20 个前沿模型 / 6 家厂商，0.75 阈值下最高 **82.2%**（论文）/ leaderboard 更新后 **83.6%**；**63.3% 的失败是认知类（提前停止、综合错误），而非工具调用类**。
- **缺陷（重要）**：
  1. **工具库只有 220 个，且每任务暴露 10–25 个 —— 达不到"千级 + 全库检索"**（D1/D2 打折扣）。这是它最大的可扩展点。
  2. **评分区间不统一、被误引**：2025-09 榜单版是二元判分 GPT-5 44.5%（40+ server / 300+ 工具），论文版是 claim 覆盖 82.2%（36 server / 220 工具）—— 数字不可比，引用时极易出错（来源：AI Agent Engineering 对该差异的分析）。
  3. 500 条私有任务，外部只能复现一半。
  4. **无用户侧多轮**。

### 3.3 LiveMCPBench（检索瓶颈量化最清晰）— arXiv:2508.01780，中科院软件所，KDD 2026

- **工具来源**：**70 个 MCP server / 527 个工具**，打包为 Docker 镜像 `hysdhlx/livemcpbench`。
- **挑选原则（关键）**：从数千个 MCP server 配置中系统筛选 **"无依赖"**（不需要额外 API key）的高质量工具 —— 目的是消除"到处申请 API key"带来的不可复现。
  - **代表性判断**：可复现性拉满，但**选择偏差明显**：偏向免费、无鉴权、轻量的工具，缺少企业级/付费/带副作用的真实服务。
- **任务构造**：**两阶段人工流程** —— ① 提案者写场景、标注所需 MCP server、标注"关键点"（Key Points，任务成功必须满足的子条件）；② 验证者复核唯一性、可解性、无错误。95 个任务，6 个日常域：Office 33% / Lifestyle 16% / Leisure 15% / Finance 14% / Travel 13% / Shopping 9%。
- **检索与执行**：MCP Copilot Agent = ReAct + 工具路由。**分层检索**：embedding 召回 top-5 server，再在每个 server 内召回 top-3 工具（社区复现资料中的默认配置 `TOP_SERVERS=5`、`TOP_TOOLS=3`、`text-embedding-3-small`）。真实调用 MCP server。
- **评分**：LiveMCPEval，**LLM-as-a-Judge 直接验证任务结果**（而非比对固定输出），用"关键点"核验，支持动态数据源与多条有效解；与人工一致率 **81%**。
- **结果**：10+ 前沿模型，Claude-Sonnet-4 **78.95%**，多数模型 30–50%；**近 50% 的失败是检索错误**（选错 server 或选错工具），是首要瓶颈；把每轮召回从 5 个降到 1 个，成功率从 78.95% 掉到 **64.21%**。
- **缺陷**：
  1. 工具数 527，未到千级；
  2. 95 个任务太少，统计噪声大；
  3. LLM-as-Judge 有风格偏置，且不验证"真实副作用"（如邮件是否真发出）。

### 3.4 ComplexMCP（检索失败机理最深）— arXiv:2605.10787，阿里，2026

- **工具来源**：**15 个 MCP server / 315 个工具**。其中 **7 个有状态沙盒**（LightOS / LightTalk / LightShop / LightWeather / LightFlight / LightStock / LightNews）提供 150+ **相互依赖**的有状态工具；另 8 个无状态（Math / Crypto / Chem / Time / Network / String / Unit / Graph）。
- **任务构造**：**47 个人工精心策划任务**，每条配**人工标注的真值轨迹**；指令中不出现任何工具名或提示，强制模型自己发现。最难的单个任务需协调 **>30 个不同工具、>60 次调用**。
- **动态性**：**种子驱动（seed-driven）架构**——同一个种子同时决定高熵初始状态和**执行期随机扰动**（API 失败、网络延迟），既有真实随机性又完全可复现。
- **检索实验（对课题最有价值的一段）**：
  - full-context：把 315 个工具描述（约 **30,000 tokens**）塞进 system prompt，平均 11 轮 → 提交 12 次 ≈ **36 万 tokens**，成功率 **55.31%**（Gemini-3-Flash）；
  - RAG（all-MiniLM-L6-v2，k=30/60）：token 大降，成功率崩到 **27.65%**；
  - **Iterative RAG**（给模型一个 `retrieve_tools` 工具，按需现检索）：prompt 仅 334 tokens，成功率 **36.88%**。
  - **结论：在工具互相依赖的场景下，向量检索召不回"语义不相似但必需的中间步骤工具"，所有检索方案都打不过 full-context。** 这是"检索器"设计的核心难点，也是课题必须正面解决的问题。
- **结果**：人类基线 **93.61%**，最佳模型 Gemini-3-Flash **55.31%**；三大瓶颈：**①工具检索饱和 ②过度自信（跳过必要的环境验证）③战略性失败主义（把失败合理化而非重试恢复）**。
- **缺陷**：只有 47 个任务（作者明确说是为换取确定性做的取舍，扩展需人工标注真值轨迹，成本高）。

### 3.5 DynamicMCPBench（最新、可复用框架）— arXiv:2607.20531，EMNLP 2026

- **定位**：**不是固定数据集，而是可重跑的框架**——从业者可以接自己的 MCP server、自己的任务来测模型。
- **规模**：24 个模型 × **121 个 server** × **750 个任务**（15 类 × 50，每类针对一种工具使用挑战）。
- **任务与评分（创新点）**：框架自动生成真实目标 → 实时跑出一条成功轨迹 → 把轨迹**蒸馏成"与路径无关的效应检查点"（path-agnostic effect checkpoints）** → 只评判被测 agent 是否复现了这些**效应**，**从不评最终答案**。指标 **pass³**（三次独立尝试全成才算解出）。人工验证一致率 0.76。
- **结果**：最强 agent 只解出约一半；**31% 的任务没有任何模型解出**；工具链越长越崩（最短链 39% → 最长链 13%）。
- **缺陷**：工具总数未披露；未说明是否需要检索；"效应检查点"对无副作用（只读）任务不适用。

### 3.6 MCP-Universe / MCP-Bench / MCPMark（真实执行派，但工具库小）

- **MCP-Universe**（arXiv:2508.14704）：231 任务 / 11 个真实 server / 133 工具，6 域（位置导航、仓库管理、金融分析、3D 设计、浏览器自动化、网络搜索）。**默认只连任务相关 server**，即工具是"给"的而非"检索"的；扩展实验连 7 个 server / 94 个工具后性能明显下降。评分用 **execution-based**（4 格式 + 32 静态 + 48 动态评估器），动态评估器会去抓实时 ground truth。GPT-5 43.72%、Grok-4 33.33%、Claude-4.0-Sonnet 29.44%；GPT-5 平均 8.22 步。
- **MCP-Bench**（arXiv:2508.20453，ICLR 2026）：28 个 live server / 250 工具，金融/旅行/科学计算/学术搜索。**强调从模糊指令（不点名工具）检索工具 + 多跳轨迹 + 跨工具协调**，三层评估（工具级 schema 理解与使用 / 轨迹级规划 / 任务完成），20 个模型。
- **MCPMark**（arXiv:2509.24002）：127 个任务，**每个任务有策划好的初始状态 + 程序化验证脚本**，覆盖 **CRUD**（不只是 read-heavy）。**平均 16.2 轮执行、17.4 次工具调用**——是目前公开 MCP benchmark 里交互深度最大的。gpt-5-medium pass@1 仅 52.56%、pass⁴ 33.86%，claude-sonnet-4 与 o3 均 <30%。

### 3.7 MCPToolBench++（最可惜的一个）— arXiv:2508.07575，蚂蚁集团

- **收集侧**：截至 2025-07，从 **smithery.ai、deepnlp.org、pulsemcp.com、modelscope.cn** 等市场与 GitHub 收集 **4,000+ MCP server、40+ 类别**。
- **落地侧**：最终 benchmark 只用了 **6 个域**（Browser / File System / Search / Map / Finance / Pay）、**87 个工具**、**1,509 条样例**（Map 500、Pay 310、FileSystem 241、Browser 187、Search 181、Finance 90）。
- **任务构造**：**全自动 LLM 流水线**（工具采样 → LLM 生成带槽模板 → LLM 生成合法参数值 → 填槽 → 重写为自然语言 → 语义检查 + 合理性检查过滤），**无人工标注**。多步链长度 2–10。
- **评分**：AST 静态匹配 + AST-DAG（多步依赖图）+ **Pass@1（真实执行并对齐输出）** + 工具调用成功率。5 个模型（GPT-4o / Qwen2.5-max / Claude-3.7-Sonnet / Kimi-K2 / Qwen3-coder）。
- **最有价值的发现**：**AST 高不等于 Pass@1 高**——Search 上 Kimi AST 0.732 > Claude 0.728，但 Pass@1 只有 0.368 vs 0.620，因为 Claude 更倾向选成功率更高的 google-search 工具。**说明"选对工具"和"调通工具"是两件事，必须真跑。**
- **论文自己也指出**：工具 schema 太长（单工具平均 288 tokens），需要 **Tool Dispatcher 把约 100 个候选降到约 10 个**——但没实现。
- **结论：4,000 个 server 的采集成果没被用在评测里，这是现成的、可直接补位的"千级工具库"资源。**

### 3.8 MCP-Zero（明确的不符合项，但数据集有用）— arXiv:2506.01056

- 从官方 `modelcontextprotocol/servers` 仓库收集 396 个 server，过滤后 **308 个 server / 2,797 个工具**，建成 MCP-tools 检索数据集。
- 方法论：Active Tool Request + **分层语义路由**（先 server 后 tool，score = (s_server × s_tool) × max(s_server, s_tool)）+ 迭代能力扩展。token 降低最多 98%。
- **为何不符合课题**：**只评"检索到正确工具"，不执行 MCP server、没有执行反馈、没有多轮任务结果评估**。如会议纪要所说，是"只测检索"的典型。
- **但它的 MCP-tools 数据集（2,797 工具 / 308 server）是构建千级工具库最现成的素材**，已被 Stacklok 等工业界用于检索器对比评测。

### 3.9 相邻参照：Toolathlon / TheAgentCompany / τ-bench

- **Toolathlon**（arXiv:2510.25726，ICLR 2026，HKUST NLP）：32 个真实软件应用、**604 个工具（多数基于 MCP server）**、108 个人工任务、**平均约 20 轮交互**、专用验证脚本严格判定。Claude-4.5-Sonnet 初版 38.6%；2026-06 发布 Toolathlon-Verified 后榜单大幅上升（GLM-5.3-Flash 78.4% pass@1，平均 22–45 轮、36–49 次工具调用）。**但它没有说明工具是否需要检索**，604 个工具是否全量暴露未知。
- **TheAgentCompany**（CMU）：175 个职场任务，checkpoint 制（程序化 + LLM 评判），有 LLM 扮演的"同事"需要沟通 —— **唯一有"社会性多轮交互"的设定**，值得借鉴到 MCP 场景。
- **τ-bench**（Yao et al. 2025）：retail / airline 域，**有 user simulator 做真正的多轮对话** + 策略遵守度评测 —— 但工具是普通 API 不是 MCP。**"用户侧多轮"这一点上 MCP benchmark 全军覆没，τ-bench 是唯一可借鉴的范式。**

### 3.10 工业界侧证（为什么说这个课题是真问题）

- **Anthropic Tool Search Tool**（2025-11，Advanced Tool Use beta）：MCP 工具定义会吞掉上下文——5 个 server 58 个工具 ≈ 55K tokens，作者自述见过 **134K tokens** 的工具定义。方案是 `defer_loading: true` + 搜索工具（regex 变体 `tool_search_tool_regex_20251119` / BM25 变体 `tool_search_tool_bm25_20251119`，或自研 embedding 检索），**支持上万工具的目录，每次返回 3–5 个**。上下文从 ~77K 降到 ~8.7K（省 85%）；内部 MCP 评测上 Opus 4 **49% → 74%**、Opus 4.5 **79.5% → 88.1%**（注：**这是 Anthropic 内部评测集，未公开**）。
- **Cloudflare "Code Mode"**（2025-09-26）：只用 `search()` + `execute()` 两个工具暴露整个 Cloudflare API，约 1,000 tokens —— 独立地得出与 Anthropic 几乎相同的结论。
- **Stacklok MCP Optimizer**（2025-10-28）：语义 + BM25 混合检索，在 MCP-tools 的 2,792 个工具上测得选择准确率 94% vs Anthropic Tool Search Tool 的 34%（厂商自测，口径不同需谨慎）。
- **Crawlora 实测**（2026-10-19）：一个 **3,642 工具的 MCP server**，四个主流 coding agent 的处理方式差异达 260 倍（Claude Code 全量声明 2.7MB vs Pi 10KB），且"search the web"这个查询下 `web_search` 在各家的排序分别是第 2 / 第 6 / 未进前 8 —— **真实世界里大规模工具发现远未解决**。

---

## 4. 逐条回答会议提出的问题

### Q1：这些平台各自做到什么程度？有没有包含多轮调用？

**三种"多轮"必须分开看，混为一谈会误判：**

| 层次 | 含义 | 覆盖情况 |
|---|---|---|
| L1 多步工具调用链 | 一个任务内连续调用多个工具，上一轮输出喂给下一轮 | **几乎全部都有**（MCP-Atlas 3–6 次；MCP-Universe 平均 8.22 步；ComplexMCP 平均 11 轮；MCPMark 16.2 轮 / 17.4 次；Toolathlon 约 20 轮） |
| L2 有状态/条件依赖 | 后一步依赖前一步结果，工具间有前置条件 | **少数**：MCP-Atlas（1/3 任务含条件分支）、ComplexMCP（强相互依赖）、MCPMark（CRUD 全链路） |
| L3 用户侧多轮对话 | 真实 user turn：追问、指代、改需求、上下文延续 | **基本空白**（仅 τ-bench / TheAgentCompany 这类非 MCP 范式做了） |

**结论：现有平台"多轮"都停留在 L1，少数到 L2，L3 是空白。** 老师说的"不测多轮调用实际应用意义不大"，如果指的是 L1，那现有平台基本都做到了；如果指 L3，**那就是全行业空白，正是课题的切入点**。

### Q2：工具来源是什么？有没有代表性？

| 来源类型 | 代表平台 | 代表性评价 |
|---|---|---|
| 官方 MCP 仓库（modelcontextprotocol/servers） | MCP-Zero（308 server / 2,797 工具） | 规范但偏开发者工具（文件/git/搜索），缺业务服务 |
| MCP 市场 + GitHub（smithery / pulsemcp / modelscope） | MCPToolBench++（4,000+ server） | 覆盖面最广，但质量参差、大量不可调用 |
| 社区精选 + Docker 重打包（筛掉需 API key 的） | LiveMCPBench（70 server / 527 工具） | 可复现性最好，**但系统性偏向免费、无鉴权、无副作用的小工具** |
| 生产级真实 server（需 key 但装进容器） | MCP-Atlas（36 server / 220 工具）、MCP-Bench（28 live server） | 真实度最高，代表性最好，但规模受限 |
| 真实 SaaS 的 REST API 直包成 MCP | TheMCPCompany（18,000+ 工具） | 真实度最高、规模最大，但**工具粒度=API endpoint，与 MCP 生态分布不一致** |
| 自研 / 改造的 MCP server | ComplexMCP（15 server / 315 工具）、MCP-Persona（12 server 模拟器） | 可控、可复现、能做状态依赖，但**是"人造"的，不是从市场抓的** |

**判断：没有一个平台的工具来源同时满足"规模大 + 分布真实 + 可复现"三者。** 要么真实但小（MCP-Atlas），要么大但不真实（TheMCPCompany 的 API 粒度 / MCPToolBench++ 的采集库没用上），要么可复现但偏（LiveMCPBench 筛掉了所有需要鉴权的服务）。

### Q3：挑选工具的原则是什么？

各家的筛选口径差异很大，且**大多没写清楚**：

- **LiveMCPBench**：明确写"筛掉需要额外 API key 的"→ **可复现优先**。
- **MCP-Atlas**：真实生产 server + 能构成跨 server 工作流 + 领域分桶 → **真实性与可编排性优先**。
- **MCPToolBench++**：从 40+ 类收到 4,000+ server，最终只留 6 个域 87 个工具，标准是"经过测试、可免费访问或有足够免费额度"→ **可调用性优先**，代价是丢弃了 98% 的语料。
- **ComplexMCP**：自研，标准是"能构造相互依赖的状态链"→ **依赖结构优先**。
- **TheMCPCompany**：不挑，全量 → **规模优先**。
- **MCP-Zero**：MCP 合规性 + 文档完整性过滤（396 → 308）→ **规范优先**。

**可扩展点：目前没有任何一家给出"面向海量工具库的、可复现的工具筛选与分层原则"**（例如：按 server 流行度采样、按调用频率分层、按领域配额、按干扰项难度分级构造）。这本身就是课题可以产出的贡献。

### Q4：任务是如何构造的？需不需要补充任务？

四种范式：

| 范式 | 代表 | 优点 | 缺点 |
|---|---|---|---|
| **人工专家撰写 + 交叉校验** | MCP-Atlas（1,000）、MCP-Universe（231，含"不用 MCP 就能做/5 次重试内必过就淘汰"的难度过滤）、ComplexMCP（47 + 真值轨迹）、LiveMCPBench（95，提案者+验证者两阶段 + Key Points） | 质量高、语义真实 | 贵、慢，规模上不去 |
| **LLM 全自动合成** | MCPToolBench++（1,509）、MCPEval（676） | 规模大、便宜 | **无人复核**，语义噪声、分布偏差 |
| **框架自动生成 + 真实轨迹蒸馏** | DynamicMCPBench（750，自动出目标→跑出成功轨迹→蒸馏效应检查点） | 可复现、可接任意 server、天然适配 live 数据 | 依赖"能跑出成功轨迹"这一前提 |
| **模拟器 + 工具链采样** | MCP-Persona（173，先 traverse 真实 server 行为再用 LLM 合成 Python 模拟器） | 规避隐私与真实账号 | 分布与真实有 gap |

**需不需要补充任务？需要，而且这是必答题。** 理由：
1. **规模不足**：符合度较高的几个里，ComplexMCP 只有 47 条、LiveMCPBench 95 条、MCPMark 127 条、MCP-Universe 231 条 —— 统计功效不够，模型间 2–3 个百分点的差异不可信。
2. **难度分布不足**：MCP-Atlas 是唯一上千条的（1,000），但 3–6 次调用的深度偏浅；MCPMark 深度够（17.4 次）但只有 127 条。**"大规模 × 深交互"的象限是空的。**
3. **L3 用户侧多轮任务完全缺失**，必须新造。
4. **干扰项/负样本设计不系统**：只有 MCP-Atlas 显式构造了 5–10 个语义相近干扰项，其余靠大工具库自然产生噪声。

### Q5：评测平台是如何搭建的？

典型的四层架构（可照搬）：

```
① 工具层：MCP server 集合（Docker 容器化 / live 线上 / 自研沙盒）
② 检索层：embedding 或 BM25 检索器（server 级 → tool 级两级路由）
③ Agent 层：ReAct / MCP Copilot / OpenHands / 框架自带 loop，模型即被测对象
④ 评分层：LLM-as-Judge / 程序化验证脚本 / 状态差分 / claim 覆盖 / effect checkpoint
```

各家的具体选型：

| 平台 | ① 工具层 | ② 检索层 | ③ Agent 层 | ④ 评分层 |
|---|---|---|---|---|
| LiveMCPBench | Docker（70 server） | embedding，top-5 server → top-3 tool | MCP Copilot（ReAct + 路由） | LLM-as-Judge（Key Points） |
| MCP-Atlas | Docker（36 真实 server，有状态预置种子数据） | 无显式检索器，靠每任务受控暴露 10–25 个 | 标准 tool-calling loop | claim-level 覆盖（阈值 0.75） |
| ComplexMCP | 自研沙盒（15 server），种子驱动 | all-MiniLM-L6-v2，RAG k=30/60 / Iterative RAG | ReAct | **状态差分**（Rc/Rb） |
| MCP-Universe | 线上 live server | 无（默认只连相关 server） | ReAct / OpenAI Agent SDK | 84 个 execution-based 评估器 |
| TheMCPCompany | 真实 SaaS REST API 封装 | 未公开具体检索器 | **OpenHands** | checkpoint + 成本 |
| DynamicMCPBench | 121 个 live server | 未说明 | 未说明 | **effect checkpoints + pass³** |
| MCPMark | 真实工具 + 策划初始状态 | 无 | minimal tool-calling loop | 每任务一个程序化验证脚本 |

**评分层的四代演进**：字符串/答案匹配 → LLM-as-Judge → 程序化验证脚本（execution-based）→ **状态/效应级判分**（ComplexMCP 的差分、DynamicMCPBench 的 effect checkpoint）。**状态级判分是最新方向，最抗"路径多样性"和"动态数据"两大干扰。**

### Q6：符合要求的平台中哪个最先进？

**分维度回答：**

- **工具规模最先进**：**TheMCPCompany**（18,000+ 工具，唯一做 oracle vs retrieval 对照的万级实验）。
- **工程完整度 / 可复用性最先进**：**MCP-Atlas**（1,000 任务、36 真实 server、Docker harness 开源、受控工具暴露 + 干扰项、claim 评分、11 类诊断、公开 leaderboard、20 个模型）—— **最适合作为"拿来改"的基线**。
- **评测方法论最先进**：**DynamicMCPBench**（可重跑框架 + 路径无关的效应检查点 + pass³ + 24 模型 × 121 server）—— 解决了 live/stateful 数据下"标准答案不稳定"的根本难题。
- **检索机理分析最先进**：**ComplexMCP**（full-context vs RAG vs Iterative RAG 三方对照 + 人类基线 + 三大瓶颈定性）。

**如果只能选一个作为课题的扩展基线：MCP-Atlas。**
理由：它的 harness、任务 schema、claim evaluator 全部开源（`github.com/scaleapi/mcp-atlas`），容器化跑真实 MCP server，评分与路径解耦，**唯一缺的就是"工具库不够大、没有检索器、没有用户侧多轮"**——而这三样恰好是课题要补的。把 MCP-Zero 的 2,797 工具库或 MCPToolBench++ 的 4,000+ server 采集库接进它的 harness，再加一层检索器和多轮任务，就是一条非常干净、可发论文的扩展路线。

**备选基线：ComplexMCP**（如果想主打"检索器为什么在千级工具下失效"这个科学问题，它的对照实验设计和人类基线是最完整的）。

### Q7：它有什么缺陷或可扩展的地方？

汇总成 10 个可扩展点（按"投入产出比"排序）：

1. **【最大缺口】千级工具库 + 检索 + 执行三者从未合体。** MCP-Zero 有 2,797 工具不执行；MCPToolBench++ 有 4,000+ server 只用了 87 个工具；MCP-Atlas 有真实执行只有 220 工具。**把三者拼起来本身就是贡献。**
2. **【最大空白】用户侧多轮（L3）无人做。** 现有"多轮"全是 agent loop 内的多步。应构造"追问 / 指代（'再把刚才那个发给他'）/ 中途改需求 / 跨轮复用上一轮检索到的工具"的任务族，借鉴 τ-bench 的 user simulator 范式。
3. **检索器与被测模型耦合不清。** 只有 TheMCPCompany 做了 oracle vs retrieval 的消融；应该把"检索器固定 vs 检索器可换"、"top-k 大小"、"召回后是否重排"作为受控变量，这样评出的才是**模型**的能力而不是检索器的能力。
4. **工具库构成没有分层设计。** 没有一家给出"多少目标工具、多少同类干扰项、多少跨领域噪声"的配额规则。ComplexMCP 已证明：**语义相似 ≠ 功能依赖**，检索器最容易漏掉"作为中间步骤必需但语义不相似"的工具（prerequisite tool）—— 应专门构造这类"依赖型干扰"样本。
5. **缺乏过程级诊断指标。** 只有少数平台区分"检索错 / 选择错 / 参数错 / 编排错 / 提前停止 / 综合错"。建议统一为：**检索召回率@k → 工具选择准确率 → 参数构造正确率 → 依赖顺序满足率 → 最终结果正确率** 五段漏斗（TRAJECT-Bench 的 tool selection / argument correctness / dependency-order satisfaction 就是这个思路，值得吸收）。
6. **评分口径不统一导致数字不可比。** MCP-Atlas 就出现了 44.5%（二元判分）vs 82.2%（0.75 claim 覆盖）两种口径。新 benchmark 应同时报多个阈值与二元判分，并明确 harness 版本。
7. **真实性与可复现性的权衡没被正面处理。** live server 真实但会变（API 涨价、限流、下线），Docker 可复现但偏。可行方案：**录制-回放（record & replay）+ 定期刷新快照**，或像 MCP-Persona 那样"先 traverse 真实行为、再用 LLM 合成模拟器"。
8. **成本/效率维度缺失。** 只有 TheMCPCompany 和 MCP-RADAR 报了成本/资源效率。海量工具场景下"检索轮数、token 消耗、端到端延迟"是核心工程指标，应纳入（Anthropic 的实测显示全量 vs 检索的上下文差 8 倍以上）。
9. **负样本与鲁棒性测试不足。** 应加入：工具不存在 / 工具返回错误 / 参数越界 / server 超时 / 同名不同 server 的工具 / 功能重叠工具的代价差异 —— ComplexMCP 已发现"战略性失败主义"（模型遇错就合理化放弃），这是极有价值的评测维度。
10. **缺少"副作用正确性"校验。** LiveMCPBench 自己都承认只评日志、不验真实副作用（邮件是否真发出）。有写操作（CRUD）的任务应做真实状态校验（MCPMark、ComplexMCP 的状态差分是正确方向）。



---

## 6. 出处清单

**核心论文（arXiv）**

| 编号 | 标题 / 平台 | 链接 |
|---|---|---|
| 2510.19286 | TheMCPCompany: Creating General-purpose Agents with Task-specific Tools | https://arxiv.org/abs/2510.19286 ｜ 代码 https://github.com/Reza-esfandiarpoor/the-mcp-company |
| 2602.00933 | MCP-Atlas: A Large-Scale Benchmark for Tool-Use Competency with Real MCP Servers (Scale AI, v1 2026-01-31, v3 2026-05-19) | https://arxiv.org/abs/2602.00933 ｜ 代码 https://github.com/scaleapi/mcp-atlas |
| 2508.01780 | LiveMCPBench: Can Agents Navigate an Ocean of MCP Tools? (KDD 2026) | https://arxiv.org/abs/2508.01780 ｜ https://icip-cas.github.io/LiveMCPBench |
| 2605.10787 | ComplexMCP: Evaluation of LLM Agents in Dynamic, Interdependent, and Large-Scale Tool Sandbox | https://arxiv.org/abs/2605.10787 |
| 2607.20531 | DynamicMCPBench: A Trace-Grounded, Effect-Scored Benchmark for LLM Agents over Live MCP Servers (EMNLP 2026) | https://arxiv.org/abs/2607.20531 |
| 2508.14704 | MCP-Universe: Benchmarking LLMs with Real-World MCP Servers | https://arxiv.org/abs/2508.14704 ｜ https://mcp-universe.github.io |
| 2508.20453 | MCP-Bench (Accenture, ICLR 2026) | https://arxiv.org/abs/2508.20453 ｜ https://github.com/Accenture/mcp-bench |
| 2509.24002 | MCPMark: A Benchmark for Stress-Testing Realistic and Comprehensive MCP Use | https://arxiv.org/abs/2509.24002 |
| 2508.07575 | MCPToolBench++: A Large Scale MCP Tool Use Benchmark (蚂蚁集团) | https://arxiv.org/abs/2508.07575 ｜ https://github.com/mcp-tool-bench/MCPToolBenchPP |
| 2506.01056 | MCP-Zero: Active Tool Discovery for Autonomous LLM Agents | https://arxiv.org/abs/2506.01056 |
| 2508.15760 | LiveMCP-101: Stress Testing and Diagnosing MCP-enabled Agents | https://arxiv.org/abs/2508.15760 |
| 2505.16700 | MCP-RADAR: A Multi-Dimensional Benchmark for Tool Use | https://arxiv.org/abs/2505.16700 |
| 2507.12806 | MCPEval: Automatic MCP-based Deep Evaluation (Salesforce) | https://arxiv.org/abs/2507.12806 ｜ https://github.com/SalesforceAIResearch/MCPEval |
| 2509.09734 | MCP-AgentBench: Evaluating Real-World Language Agent Performance with MCP-Mediated Tools | https://arxiv.org/abs/2509.09734 |
| 2506.07672 | MCPWorld: A Unified Benchmarking Testbed for API, GUI, and Hybrid Computer Use Agents | https://arxiv.org/abs/2506.07672 |
| 2510.24563 | OSWorld-MCP: Benchmarking MCP Tool Invocation In Computer-Use Agents | https://arxiv.org/abs/2510.24563 |
| 2606.02470 | MCP-Persona: Benchmarking LLM Agents on Real-World Personal Applications (ICML 2026) | https://arxiv.org/abs/2606.02470 ｜ https://github.com/wwh0411/MCP-Persona |
| 2510.25726 | The Tool Decathlon (Toolathlon), ICLR 2026, HKUST NLP | https://arxiv.org/abs/2510.25726 ｜ https://toolathlon.xyz |
| 2510.04550 | TRAJECT-Bench: A Trajectory-Aware Benchmark for Evaluating Agentic Tool Use (ICLR 2026) | https://arxiv.org/abs/2510.04550 |
| — | TheAgentCompany (CMU, 175 tasks) | https://github.com/TheAgentCompany/TheAgentCompany |

**榜单 / 项目页**

- Scale AI MCP-Atlas Leaderboard（含 2026-04 评测更新说明：20 轮上限改为 100 次工具调用预算）: https://scale.com/leaderboard/mcp_atlas
- Toolathlon 官方榜单（Toolathlon-Verified, 2026-06-30）: https://toolathlon.xyz

**工业界资料**

- Anthropic, *Introducing advanced tool use on the Claude Developer Platform*（Tool Search Tool / Programmatic Tool Calling / Tool Use Examples，含 134K tokens、85% 上下文节省、Opus 4 49%→74% 等内部评测数据）: https://www.anthropic.com/engineering/advanced-tool-use
- Cloudflare, *Code Mode*（2025-09-26，search + execute 两工具暴露全量 API）: 见 Cloudflare 官方博客
- Stacklok, *MCP Optimizer vs Anthropic Tool Search Tool*（2,792 工具对比）: https://stacklok.com/blog/stackloks-mcp-optimizer-vs-anthropics-tool-search-tool-a-head-to-head-comparison
- Crawlora, *3,642 工具 MCP server 上四个 coding agent 的工具发现行为实测*（2026-10-19）: https://crawlora.net/ja/blog/mcp-large-server-tool-discovery-clients-2026
- AI Agent Engineering, *MCP-Atlas Says 44.5% and 82.2%. Ask Which Number.*（评分区间不一致的分析）: https://ai-agent-engineering.org/news/mcp-atlas-says-445-and-822-ask-which-number

---

## 7. 如果只推三家：Top-3 推荐

> **先说清楚一件事**：这三家**没有一家同时满足 D1（千级工具）+ D2（检索）+ D3（真实执行）+ D4（多轮）**。所以下面推荐的不是"拿来就用"，而是**"拿来拼"**——三家各补一块，合起来正好覆盖课题的全部要素。如果必须在"规模"和"可执行"之间二选一，我建议选**可执行**，因为规模是可以自己补的（MCP-Zero 的 2,797 工具库、MCPToolBench++ 的 4,000+ server 采集库都是现成素材），而一套经过验证的 harness + 评分体系是自己造不出来的。

### 排名与角色

| 排名 | 平台 | 出处 | 在课题中的角色 | 一句话理由 |
|---|---|---|---|---|
| **TOP 1** | **MCP-Atlas** | arXiv:2602.00933（Scale AI, 2026） | **主基线 / 工程底座**（直接 fork 改造） | 工程完整度全行业第一：1,000 任务 + 36 个真实 server 全 Docker 化 + 受控工具暴露（含干扰项）+ claim-level 评分 + 11 类失败诊断 + 开源 harness + 公开榜单。**它唯一缺的三样（工具库小、无检索器、无用户多轮）恰好就是课题要补的三样**——这是最干净的扩展位。 |
| **TOP 2** | **LiveMCPBench** | arXiv:2508.01780（中科院软件所，KDD 2026） | **检索层设计范式 + 检索瓶颈的量化证据** | 唯一把"检索"做成一等の公民并给出消融数据的：server→tool 两级路由、把 top-5 收到 top-1 成功率从 78.95% 掉到 64.21%、**近 50% 的失败是检索错误**。课题若要论证"为什么必须做检索层"，这组数字是最硬的引用。 |
| **TOP 3** | **ComplexMCP** | arXiv:2605.10787（阿里, 2026） | **检索失效机理 + 依赖链任务设计 + 对照实验模板** | 唯一做 full-context / RAG / Iterative RAG 三方对照并给出人类基线（93.61% vs 55.31%）的；明确指出**向量检索召不回"语义不相似但必需的中间步骤工具"**——这是千级工具下检索器设计的头号难题，也是课题检索器必须正面回答的问题。 |

### 三家在七个维度上的逐项评分（★★=满足，★=部分，○=不满足）

| 维度 | MCP-Atlas | LiveMCPBench | ComplexMCP |
|---|---|---|---|
| D1 工具库千级 | ○（220） | ★（527） | ★（315） |
| D2 检索而非直给 | ★（每任务受控暴露 10–25 个 + 5–10 干扰项，未做全库检索） | ★★（两级路由，top-5 server→top-3 tool） | ★★（三种检索策略对照 + `retrieve_tools` 工具） |
| D3 真实 MCP 执行 | ★★（36 个生产级 server，Docker） | ★★（70 server，Docker，筛掉需 API key 的） | ★（自研有状态沙盒，真实度打折但可控） |
| D4a 单任务多步 | ★★（3–6 次，1/3 含条件分支） | ★★（ReAct 多轮） | ★★（平均 11 轮，最难 >60 次调用） |
| D4b 用户侧多轮 | ○ | ○ | ○ |
| D5 评的是模型 | ★★（20 个模型 / 6 家厂商） | ★★（10+ 前沿模型） | ★★（多模型 + 人类基线 93.61%） |
| D6 映射真实 agent 流程 | ★★（装一堆 server → 发现 → 编排） | ★★（同左） | ★（人造沙盒，流程真实但生态不真实） |
| **合计** | **9 / 14** | **11 / 14** | **10 / 14** |

> 注意：**合计分最高的是 LiveMCPBench（11），但第一名我给 MCP-Atlas。** 理由是评分表只反映"贴合度"，不反映"可改造性"——LiveMCPBench 只有 95 个任务、评分靠 LLM-as-Judge（不验真实副作用），当底座撑不住；而 MCP-Atlas 的 harness、任务 schema、claim evaluator **全部开源**（`github.com/scaleapi/mcp-atlas`），是唯一能真正 fork 下来改成千级工具库的。

### 为什么不是这三家（遗珠说明）

| 落选平台 | 为什么没进前三 |
|---|---|
| **TheMCPCompany**（18,000+ 工具） | 工具规模的天花板，也是唯一做 oracle vs retrieval vs browser 三组对照的万级实验，**引用价值极高**，但：① 评的是 OpenHands 这个 agent 而非裸模型（违反 D5）；② 工具来自"一个 REST endpoint = 一个工具"，粒度与 MCP 市场分布不一致；③ 需要真实 Azure 账号与费用，第三方难复现。 → **当"规模上限"的证据引用，不当搭建底座。** |
| **DynamicMCPBench**（121 server / 750 任务） | 评测方法论最新（路径无关的 effect checkpoint + pass³），但它**是框架不是数据集**，且工具总数、是否需要检索均未披露，无法评估 D1/D2。 → **方法论借鉴，不当基线。** |
| **MCPToolBench++**（4,000+ server 采集） | 采集成果 4,000+ server 完全没用进评测（最终只留 87 个工具），**但它是最现成的"千级工具库素材"**。→ **当工具库来源，不当平台。** |
| **MCP-Zero**（2,797 工具） | 老师明确点名的反例（只测检索不执行）。 → **数据集（MCP-tools）拿来当工具库，方法论不采纳。** |
| **MCPMark**（16.2 轮 / 17.4 次调用） | 交互深度全行业第一（平均 16.2 轮），是"深多轮"的重要参照，但工具数未披露、无检索设计。 → **任务深度设计的参照，不当基线。** |



## 8. 需要说明的不确定性

以下信息在公开材料中未披露或来源为二手，**引用前建议再核**：

1. **TheMCPCompany 的任务总数与 MCP server 数**：论文摘要与 GitHub README 均未给出；任务集来自 TheAgentCompany（175 任务）+ Azure 任务，但 Azure 部分数量未知。
2. **DynamicMCPBench 的工具总数**：摘要只给 server 数（121），未给工具数；是否必须从大池检索也未说明。
3. **MCPMark 的工具数**：摘要只给 127 任务，未披露工具/服务器数量。
4. **LiveMCPBench 的评测模型数**：论文 v2 摘要与项目页口径不一致（10 / 12）；检索配置 top-5 server / top-3 tool 来自第三方复现资料，非论文正文。
5. **MCP-Atlas 的 44.5% 数字**：来自 2025-09 的 Scale 榜单博客（二元判分口径），非论文；论文口径为 82.2%（0.75 claim 覆盖）。
6. **Toolathlon 的工具暴露方式**：摘要未说明 604 个工具是否全量给到 agent，也未说明是否需要检索。
7. **Anthropic 的 49%→74% / 79.5%→88.1%**：明确标注为**内部 MCP 评测集，未公开**，不可作为第三方对比依据。
