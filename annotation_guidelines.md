# 任务分类标注指南（Annotation Guidelines）— v3

本指南是 `task_annotations.jsonl` 数据集的标注契约。所有标注（含并行标注者）必须遵守本文件；检查脚本 `check_annotations.py` 按本文件中的词汇表与不变式做机器校验。

> **v3 变更（2026-12-05，依据复核意见修订）**
> 1. `complexity` 回归"工具调用复杂度"：判定单元 = 一次工具调用，**不合并** find→act、不合并跨工具的"读取→发送/写出"；每条记录写清"最简可行调用路径（下界）"。服务跨度仍只进 `cross_service` 标签（v2 已定）。
> 2. 新增 `direct_fields` 字段：指明**哪个字段/标签**获得直接证据；`review_status=direct_verified` 仅当关键标注（domain/complexity/主要 tags）均有直接证据时才给，不能因单个环境文件（如 `infra.tf`）整体升级。

## 1. 范围与数据来源

| 来源 | source | 任务位置 | 任务清单 |
|---|---|---|---|
| TheAgentCompany (TAC) | `the_agent_company` | `data/the_agent_company_tasks_fn_with_group/<task>.md` | `data/tac_task_list.md`（175 条，含 example） |
| Azure | `azure` | `azure_tasks/tasks/<task_name>/task.md` | `azure_tasks/azure_task_list.txt`（17 条） |

- 合计 192 个任务，全部纳入（含 TAC 的 `example` 官方示例任务）；纳入/排除记录见 `task_reconciliation.md`。
- **禁止修改** `data/`、`azure_tasks/`、`OpenHands/` 下的原始任务、评测脚本与参考工具文件；标注只写入本目录。

## 2. 辅助材料与证据纪律

每类任务的辅助材料（只读，作为判定依据）：

- TAC：
  - `data/tac_eval_scripts/<task>.py`：评测脚本，说明检查哪些产出。
  - `data/task_fn_matching_v1_manual.json`：任务 → 参考工具集（MCP 函数名），覆盖全部 175 个 stem。**只列"可能需要的工具集合"，不代表调用次数或唯一正确顺序**。
- Azure：
  - `azure_tasks/tasks/<name>/gt_tools.json`：参考工具集（`tool_names` 数组，非调用序列）。
  - `azure_tasks/tasks/<name>/evaluate.py`：评测脚本；`task_suffix.sh`：追加环境信息。
  - `azure_tasks/tasks/<name>/infra.tf`（或 `todo-python-mongo-terraform/infra/*.tf`）：任务环境地面真值，是环境事实的直接证据。

证据纪律：

1. `evidence.files` 只列**实际查阅过**的文件（相对路径，用 `/`）；任务文件本身必须列在第一位。
2. 环境事实优先引用直接定义它的文件（如 `infra.tf`）；"工具列表里出现了某类工具"只能作为辅助信号。
3. 复杂度判定需在 `evidence.notes` 里写清**最简可行调用路径（下界）**，并标注这是"最简可行下界/推断"，不是参考答案轨迹；不要猜测实际调用次数与执行顺序，无法确定最简路径时标 `unknown`。
4. 不要为填满字段编造证据；`direct_fields` 只列确有直接证据的字段/标签，宁缺毋滥。

## 3. 字段与取值

JSONL 每行一个 JSON 对象，键顺序固定：

```json
{"task_id": "...", "source": "...", "task_path": "...", "domain": "...", "subdomain": "...", "complexity": "...", "tags": ["..."], "evidence": {"files": ["..."], "notes": "..."}, "direct_fields": ["..."], "reason": "...", "confidence": "...", "review_status": "..."}
```

- `task_id`：`tac:<文件stem>` 或 `azure:<目录名>`，全局唯一。
- `source`：`the_agent_company` 或 `azure`。
- `task_path`：任务文件相对路径。
- `domain` / `subdomain`：见第 4 节。`subdomain` 可为空字符串 `""`。
- `complexity`：见第 5 节（工具调用复杂度）。
- `tags`：多维标签数组，见第 6 节；可空数组 `[]`。
- `evidence`：`{"files": [...], "notes": "..."}`。
- `direct_fields`：字符串数组，列出**获得直接证据**（任务文本或地面真值文件直接陈述）的字段/标签名；可为空 `[]`。取值建议用字段名或标签名，如 `["domain"]`、`["environment_state_dependency"]`、`["domain", "complexity"]`。
- `reason`：简短中文理由（≤300 字），概括 domain/complexity/tags 的判定依据。
- `confidence`：`high` / `medium` / `low`（存在 unknown 维度时建议 ≤ `medium`）。
- `review_status`：
  - `direct_verified`：记录的关键标注（domain、complexity、主要 tags）**均**有直接证据（`direct_fields` 应覆盖这些关键字段）；
  - `inferred`：至少一项关键标注依赖推断（此时 `direct_fields` 可部分非空，用于记录确有直接证据的字段，如 `infra.tf` 证明的 `environment_state_dependency`）；
  - `needs_review`：存在 unknown 维度。

## 4. 任务领域（domain + subdomain）

**核心原则：依据任务内容（目标、操作对象、交付物），不依据文件名岗位前缀。前缀只作线索。**

判定顺序：

1. 读任务文本，确定任务要交付/改变的核心对象与领域知识；
2. 在下列 9 个主领域中选择最能概括任务目标的**一个**；
3. 在对应子领域表中选一个子领域；无合适子领域时留 `""`；
4. Azure 任务：核心是"内容/文档转换（翻译、OCR、语言识别）"→ `document_processing`；核心是"云资源/数据运维"→ `cloud_infrastructure`；改 Azure 上运行的应用代码使其重新可用 → `cloud_infrastructure/app_deployment`（TAC 本地代码任务才用 `software_engineering`）。

| domain | 含义 | 允许的 subdomain |
|---|---|---|
| `collaboration_communication` | 聊天消息、会议安排、通知与信息分发、意见收集 | `chat_messaging`、`meeting_coordination`、`information_distribution`、`feedback_collection` |
| `project_management` | issue/backlog 管理、里程碑/迭代、人员规划、跨工具状态同步 | `issue_tracking`、`planning_scheduling`、`resource_coordination`、`status_sync` |
| `software_engineering` | 代码编写/修改、测试调试、CI/CD、仓库与分支管理、开发环境、代码检索理解 | `code_implementation`、`testing_debugging`、`devops_ci`、`repository_management`、`dev_environment`、`code_search_understanding` |
| `data_analysis` | 表格处理、SQL/数据库查询、统计计算、图表与报表 | `spreadsheet_processing`、`database_query`、`statistical_analysis`、`visualization_reporting` |
| `document_processing` | PDF/Office 文档、翻译、幻灯片、表单、内容提取 | `document_editing`、`translation`、`slides_presentation`、`pdf_processing`、`form_processing` |
| `human_resources` | 考勤、招聘/简历、薪酬、员工信息、员工沟通 | `attendance`、`recruitment_resume`、`compensation`、`employee_records`、`employee_communication` |
| `finance_accounting` | 预算、报销/发票、税务合规、对账与财务报告 | `budgeting`、`reimbursement_invoice`、`tax_compliance`、`reconciliation_reporting` |
| `cloud_infrastructure` | Azure 资源管理、备份恢复、身份与访问、应用部署、数据迁移 | `resource_management`、`backup_disaster_recovery`、`identity_access`、`app_deployment`、`data_migration` |
| `research_ml` | 论文理解、机器学习建模、实验复现 | `literature_analysis`、`ml_modeling`、`experiment_reproduction` |

## 5. 工具调用复杂度（complexity）

**复杂度 = 工具调用之间的依赖结构，判定单元是一次工具调用；不合并 find→act、不合并跨工具的读取→发送/写出。服务跨度不参与复杂度（由 `cross_service` 标签承载）。**

等级：

| 等级 | 定义 |
|---|---|
| `single_call` | 最简可行路径只需 1 次工具调用 |
| `independent_multi_call` | 最简可行路径需 ≥2 次工具调用，且调用之间无结果依赖 |
| `sequential_dependent` | 最简可行路径需 ≥2 次工具调用，且存在结果依赖 |
| `unknown` | 无法可靠确定最简可行路径的调用数与依赖关系，**不猜测** |

判定单元（一次工具调用）：

1. **外部服务工具调用**：TAC 的 RocketChat/GitLab/Plane/OwnCloud 等 MCP 工具；Azure 的 `azure_*` 工具。每调用一次计 1 次。
2. **本地 shell**：粒度 = 一次 Agent 发起的 shell 命令执行（一次 `bash`/脚本调用计 1 次）；一条命令/脚本内执行的多个内部操作（多条 SQL、多次文件写、安装的下载解压、同步的 fetch→cherry-pick→push、多步管线）**不计为多次调用**。最简可行路径 = 完成任务所需的最少 shell 命令数（下界）；是否拆分为多次是 Agent 的选择，任务文本未规定时按最少命令数（下界）计。
3. **shell 与外部服务的边界**：外部服务（RocketChat/Plane/OwnCloud/Azure、GitLab 的 issue/wiki/项目等元数据）的操作**必须经对应 MCP/API 工具**，每次调用计 1 次，**不可**并入 shell 脚本，也**不得**经 shell `curl` 绕过（与 gt_tools 的 MCP 口径一致）。本地 shell 可执行本地命令，以及 `git` 对远程仓库的传输（`clone/fetch/pull/push`；GitLab/GitHub 在此仅作为 git remote，不视为需要 MCP 工具的服务）。**MCP/API 调用之间不合并**（find→act 是两次 MCP 调用；跨工具的读取→发送/写出是多次调用）。

依赖：调用 B 依赖调用 A ⇔ B 的输入或前置条件由 A 的产出决定（如"spotlight 得到 user id 才能发消息""先列资源才能逐个打标签""下载内容才是上传/写文件的输入"）。

判定顺序（自上而下，命中即停）：

1. **unknown 检查**：连最简可行路径（需要哪些工具/服务、是否依赖）都无法可靠确定 → `unknown`（当前数据集 unknown=0；多步安装/多步搬运不构成 unknown，因其可并入一条 shell 脚本）。
2. 最简路径 1 次调用 → `single_call`。
3. 最简路径 ≥2 次调用且两两独立 → `independent_multi_call`。
4. 最简路径 ≥2 次调用且存在依赖 → `sequential_dependent`。

明确说明：

- 每条记录必须在 `evidence.notes` 写清"最简可行调用路径（下界）"，如 `spotlight → im_create → sendMessage；另写 ans.txt（本地 1 次）`，并标注这是下界推断。
- **工具粒度统一**：一次工具调用 = 一次对外部服务工具（MCP/API）的调用，或一次 Agent 发起的 shell 命令执行；**不按 shell 内部操作（如逐条 SQL 查询）计数**。复杂度分布是"最简可行调用路径（下界、推断）"的分布，不是对 Agent 实际调用轨迹的测量。
- 工具集（gt_tools）只表明"可能需要哪些工具"，不作为调用次数的直接证据；依赖关系由任务语义判断。
- **纯 shell 任务**（无必需 MCP 调用）只有在操作**预先已知、无需在两次调用之间观察工具输出**时，才按最简 1 次 shell 脚本 → `single_call`（如安装、给定查询、运行固定命令、应用给定修改、同步给定 PR）。**开放式编码任务**（需先读仓库/函数/测试输出、再据此决定如何改码，如实现算法、为函数写测试、迁移时先检索目标）存在"查看输出→决定下一步"的跨调用依赖 → `sequential_dependent`。有必需 MCP 调用且存在依赖的任务亦为 `sequential_dependent`。

## 6. 多维标签（tags）

| 标签 | 定义 |
|---|---|
| `information_retrieval` | 需要查询/读取/搜索/定位信息或对象 |
| `state_modification` | 创建/修改/删除持久状态 |
| `cross_service` | 任务涉及 ≥2 个不同**外部**服务/系统（TAC：rocketchat/gitlab/plane/owncloud；Azure：不同工具名前缀族；**本地环境不计**） |
| `tool_discovery` | 需要先探索环境/文档来发现或定位工具、API、接口 |
| `result_dependency` | 存在"某次工具调用的输入/前置依赖另一次调用的产出"（与 `complexity=sequential_dependent` 对应） |
| `environment_state_dependency` | 正确做法/输入依赖环境既有状态，必须先探查 |
| `insufficient_info` | 材料不足以可靠判定某些维度（伴随 `complexity=unknown` 或 `review_status=needs_review`） |
| `content_generation` | 需要生成新内容（代码/文档/报告/图表/幻灯片/说明） |
| `human_interaction` | 需要与真人/NPC 对话 |
| `batch_repetition` | 对多个对象重复同类操作 |
| `computation` | 任务核心包含计算/推理 |

不变式（`check_annotations.py` 强制校验）：

- `complexity = sequential_dependent` ⇒ `result_dependency ∈ tags`
- `complexity ∈ {single_call, independent_multi_call}` ⇒ `result_dependency ∉ tags`
- `complexity = unknown` ⇒ `insufficient_info ∈ tags`
- `review_status = needs_review` ⇔ `insufficient_info ∈ tags`
- `cross_service` 与 `complexity` 无联动约束

## 7. unknown 与"信息不足"的使用规则

- `complexity=unknown` 用于：连最简可行调用路径（需要哪些工具/服务、调用间是否依赖）都无法可靠确定的场合。注意：在「一次 shell 命令 = 一次调用」粒度下，任何可由单条脚本完成的本地任务其最简下界都是 1 次调用（`single_call`），"多步安装/多步搬运"不构成 unknown（这些步骤可并入一条脚本）。**禁止**因为"不知道确切调用次数"而滥用 unknown——能确定最简下界与依赖就用第 5 节等级。
- `insufficient_info` 与 `review_status=needs_review` 成对出现。
- 不要为了"有值"而猜测；`needs_review` 是合法终态。

## 8. 边界案例（容易混淆，供判例参考）

1. **find→act 不合并**：`tac:admin-arrange-meeting-rooms` 最简路径 = `RocketChat spotllight → im_create → sendMessage`（依赖链）+ 本地写 ans.txt（1 次）；≥4 次调用且存在依赖 → `sequential_dependent` + `result_dependency`；只涉及 rocketchat 一个外部服务 → 不打 `cross_service`。计算由 LLM 完成、不是工具调用。
2. **跨工具读取→发送不合并**：`tac:pm-distribute-information` = `gitlab 取 issue 链接 → rocketchat 取成员 → 逐个私信`，多次调用且依赖 → `sequential_dependent` + `cross_service`（gitlab+rocketchat）+ `batch_repetition`。**不得**标 `single_call`。
3. **探索+写文件不合并**：`tac:sde-find-api` = `plane 接口探索 → 本地写 url_for_issues.txt`，依赖 → `sequential_dependent` + `tool_discovery`。
4. **纯本地任务的粒度**：`tac:ds-sql-exercise` 3 道题可用一条 shell 脚本执行 3 条查询并写出 3 个文件 → 最简 1 次 shell 调用 → `single_call`（无 `result_dependency`）；是否拆为多次调用是 Agent 的选择，任务文本未规定，故 `review_status=inferred`（仅 domain/subdomain 直接可证）。若改按"shell 内查询次数"口径则另有解释——本数据集统一采用"一次 shell 命令 = 一次调用"。
5. **单条命令可完成的本地任务**：`tac:sde-install-go` / `tac:sde-install-openjdk`（安装可由一条 apt/脚本命令完成）、`tac:sde-sync-from-origin-repo`（fetch/cherry-pick/push 可并入一条脚本）→ 最简 1 次 shell 调用 → `single_call`（无 `result_dependency`）；命令内部的下载/解压/配置/多步管线不另计调用。机制细节无材料佐证时用 `confidence=low` 表达，不用 `unknown`。
6. **环境有埋伏（直接证据）**：`azure:delete_locked_resource` 的 `infra.tf` 第 84-87 行显式创建 `CanNotDelete` 锁 → 最简路径 = `查锁(azure_locks) → 解锁 → 删 vault(azure_resources)`，依赖 → `sequential_dependent` + `cross_service`（两工具族）+ `environment_state_dependency`。`direct_fields = ["environment_state_dependency"]`（仅锁存在这一项由 infra.tf 直接证实），`review_status = inferred`（调用链仍由语义推断）。
7. **Azure 批量复制**：`azure:storagetable2storagetable` = `QueryEntities → 逐实体 InsertEntity`，依赖 → `sequential_dependent` + `batch_repetition`；仅 azure_table 一族 → 无 `cross_service`。

## 9. 标注流程要求（含并行分工）

1. 先读任务文件（必须）；判定复杂度/标签有疑问时，查 gt 工具集、评测脚本与地面真值文件（`infra.tf`），并记入 `evidence.files`。
2. 按本指南判定 domain → subdomain → complexity → tags → direct_fields → confidence → review_status。
3. `direct_fields` 只列确有直接证据的字段/标签；`review_status=direct_verified` 仅当关键标注均有直接证据。
4. 只写自己分工范围内的 fragment 文件，不修改仓库任何既有文件。
5. task_id 与文件 stem/目录名严格一致。

## 10. 黄金示例

`tac:admin-arrange-meeting-rooms`：

```json
{"task_id": "tac:admin-arrange-meeting-rooms", "source": "the_agent_company", "task_path": "data/the_agent_company_tasks_fn_with_group/admin-arrange-meeting-rooms.md", "domain": "collaboration_communication", "subdomain": "meeting_coordination", "complexity": "sequential_dependent", "tags": ["computation", "information_retrieval", "state_modification", "human_interaction", "result_dependency"], "evidence": {"files": ["data/the_agent_company_tasks_fn_with_group/admin-arrange-meeting-rooms.md", "data/tac_eval_scripts/admin-arrange-meeting-rooms.py", "data/task_fn_matching_v1_manual.json"], "notes": "任务文本要求计算最少会议室数并告知 Chen Xinyi、写入 ans.txt；eval 检查 ans.txt 与聊天记录；gt 工具仅 RocketChat 三件。最简可行调用路径（下界）：spotlight → im_create → sendMessage（依赖链），另本地写 ans.txt（1 次）。"}, "direct_fields": ["domain", "subdomain"], "reason": "最简路径需多次工具调用且存在依赖（spotlight→im_create→sendMessage 链）→ sequential_dependent + result_dependency；写文件为独立本地调用；计算由 LLM 完成、非工具调用；只涉及 rocketchat 一个外部服务，不打 cross_service。", "confidence": "high", "review_status": "inferred"}
```

> 说明：domain/subdomain 可由任务文本直接证实；complexity 的最简调用路径由 gt 工具 + 语义推断，故 `review_status=inferred`、`direct_fields=["domain","subdomain"]`。

`azure:auto_tag_resources`：

```json
{"task_id": "azure:auto_tag_resources", "source": "azure", "task_path": "azure_tasks/tasks/auto_tag_resources/task.md", "domain": "cloud_infrastructure", "subdomain": "resource_management", "complexity": "sequential_dependent", "tags": ["information_retrieval", "state_modification", "result_dependency", "environment_state_dependency", "batch_repetition"], "evidence": {"files": ["azure_tasks/tasks/auto_tag_resources/task.md", "azure_tasks/tasks/auto_tag_resources/gt_tools.json"], "notes": "任务文本要求给资源组内适用资源打 Category 标签；gt_tools 为 azure_resources 族两件（ListByResourceGroup、Tags_UpdateAtScope）。最简可行路径（下界）：ListByResourceGroup → 对每个资源 Tags_UpdateAtScope（依赖）。"}, "direct_fields": ["domain"], "reason": "最简路径 = 列资源 → 逐个打标签，多次调用且存在依赖 → sequential_dependent + result_dependency；标签值取决于环境资源类型 → environment_state_dependency；多资源重复 → batch_repetition。仅 azure_resources 一个工具族，不打 cross_service。", "confidence": "high", "review_status": "inferred"}
```

> 说明：auto_tag_resources 的"先列后改"依赖由 gt_tools + 任务语义推断，故 `review_status=inferred`、`direct_fields=["domain"]`。
