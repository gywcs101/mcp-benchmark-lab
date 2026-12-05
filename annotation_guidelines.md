# 任务分类标注指南（Annotation Guidelines）

本指南是 `task_annotations.jsonl` 数据集的标注契约。所有标注（含并行标注者）必须遵守本文件；检查脚本 `check_annotations.py` 按本文件中的词汇表与不变式做机器校验。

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
  - `data/tac_eval_scripts/<task>.py`：评测脚本，说明检查哪些产出（文件、聊天记录、DB 状态等）。
  - `data/task_fn_matching_v1_manual.json`：任务 → 参考工具集（MCP 函数名）的手工映射，共 172 键（含 example），**有 3 个任务缺条目**（名单见 `stats.md`）。
  - 注意：该清单**只列"可能需要的工具集合"，不代表调用次数或唯一正确顺序**；其中也不包含本地 shell/文件系统操作。
- Azure：
  - `azure_tasks/tasks/<name>/gt_tools.json`：参考工具集（`tool_names` 数组，非调用序列）。
  - `azure_tasks/tasks/<name>/evaluate.py`：评测脚本；`task_suffix.sh`：追加到任务描述的环境信息。

证据纪律：

1. `evidence.files` 只列**实际查阅过**的文件（相对路径，用 `/`）。任务文件本身必须列在第一位。
2. 辅助材料只用于**辅助判断**（服务范围、依赖、环境状态）；不要把参考工具列表改写成"参考答案调用轨迹"。
3. 不要为填满字段编造证据。无法可靠判定的维度必须标 unknown（复杂度）或 `insufficient_info`（标签），并让 `review_status=needs_review`。

## 3. 字段与取值

JSONL 每行一个 JSON 对象，键顺序固定：

```json
{"task_id": "...", "source": "...", "task_path": "...", "domain": "...", "subdomain": "...", "complexity": "...", "tags": ["..."], "evidence": {"files": ["..."], "notes": "..."}, "reason": "...", "confidence": "...", "review_status": "..."}
```

- `task_id`：`tac:<文件stem>` 或 `azure:<目录名>`，如 `tac:admin-arrange-meeting-rooms`、`azure:auto_tag_resources`。全局唯一。
- `source`：`the_agent_company` 或 `azure`。
- `task_path`：任务文件相对路径。
- `domain` / `subdomain`：见第 4 节。`subdomain` 可为空字符串 `""`。
- `complexity`：见第 5 节。
- `tags`：多维标签数组，取值见第 6 节；可空数组 `[]`。
- `evidence`：`{"files": [...], "notes": "..."}`，`notes` 为简短中文说明（≤200 字），指出哪个材料支撑了哪些结论。
- `reason`：简短中文理由（≤300 字），概括 domain/complexity/tags 的判定依据。
- `confidence`：`high` / `medium` / `low`（存在 unknown 维度时建议 ≤ `medium`）。
- `review_status`：`direct_verified`（直接可证实：关键结论可由任务文本直接证实）／`inferred`（推断：关键结论依赖辅助材料或合理推断）／`needs_review`（待核实：至少一个维度无法可靠判定）。

## 4. 任务领域（domain + subdomain）

**核心原则：依据任务内容（目标、操作对象、交付物），不依据文件名岗位前缀（admin/sde/hr/pm/...）。前缀只作线索。**

判定顺序：

1. 读任务文本，确定任务要交付/改变的核心对象与领域知识；
2. 在下列 9 个主领域中选择最能概括任务目标的**一个**；
3. 在对应子领域表中选一个子领域；无合适子领域时留 `""`；
4. Azure 任务同样使用统一标签：核心目标是"内容/文档转换（翻译、OCR、语言识别）"→ `document_processing`；核心是"云资源/数据运维（资源 CRUD、备份、权限、部署、迁移）"→ `cloud_infrastructure`；修改的是 Azure 上运行的应用代码且目标是让它重新可用 → `cloud_infrastructure/app_deployment`（TAC 本地代码任务才用 `software_engineering`）。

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

**复杂度描述任务"内在要求"的调用结构（多次调用、依赖关系、服务跨度），不描述代理的实际执行轨迹，也不以工具数量衡量难度。**

等级：

| 等级 | 定义 |
|---|---|
| `single_call` | 任务内在结构是单次原子操作（一个动作即可完成） |
| `independent_multi_call` | 多次调用，调用之间无结果依赖，可任意顺序/并行 |
| `sequential_dependent` | 多次调用，存在结果依赖，且依赖链上的相邻调用全部属于同一服务 |
| `cross_service_multi_step` | 多次调用，存在结果依赖，且依赖链跨服务边界（一个服务的输出成为另一个服务的输入） |
| `unknown` | 现有材料无法可靠判定调用结构或依赖关系，**不猜测** |

判定顺序（自上而下，命中即停）：

1. **unknown 检查**：任务文本 + 辅助材料不足以判断"是否需要多次调用 / 是否存在依赖"→ `unknown`。
2. 单次原子操作 → `single_call`。
3. 多次调用且两两独立 → `independent_multi_call`。
4. 存在依赖 → 看依赖链是否跨服务：不跨 → `sequential_dependent`；跨 → `cross_service_multi_step`。

关键规则：

- **依赖判定**：调用 B 依赖调用 A ⇔ B 的输入需要 A 的输出（查找结果、创建的 ID、计算/下载结果等）。"先查找/创建对象再对其操作"（find→act）**算依赖**。
- **服务定义**：
  - TAC：`rocketchat`、`gitlab`、`plane`、`owncloud`、`local`（本地 shell/文件系统，算一个服务）、其他（浏览器等）。
  - Azure：`local` + 每个 `gt_tools.json` 中工具名前缀族算一个服务（`azure_blob_*`、`azure_secrets_*`、`azure_storage_*`、`azure_cosmos-db_*`、`azure_TranslatorText_*`、`azure_resources_*`、`azure_locks_*`、`azure_virtualMachine_*`、`azure_WebApps_*`、`azure_containerInstance_*`、`azure_table_*`、`azure_Ocr_*` 等）。管理面与数据面不同前缀算不同服务（如 `azure_storage_*` 与 `azure_blob_*`）。
- **克隆/获取对象规则（R2）**：任务文本已给出仓库名/具体对象（如 `root/openhands`）时，`git clone` 与后续本地操作都算 `local` 步骤，外部服务只是数据来源，不构成依赖链上的服务步骤；只有当任务要求先通过外部服务搜索/定位对象（wiki、issue、目录列表、API 查询、找人）时，该服务调用才计入依赖链。
- **内容来源规则（R3）**：由 LLM 依据任务文本推理/生成的消息或文件内容不是"服务输出"；只有当流入后续步骤的数据来自另一服务（下载内容、聊天回复、查询结果、生成的链接/ID）时，才构成跨服务依赖。
- **批量任务**（对多个对象重复 find→act 短链）：数量不影响等级 → 纯消息类批量（逐人私信等）为 `sequential_dependent` + `batch_repetition`；若批量结果还需汇总写入本地/另一服务，按跨服务依赖判定（见案例 3、9、10）。不要把"工具多"升级成"更难"。
- **开放式排障任务**（debug/fix）：内在结构是"探查→修改→验证"的依赖循环；按依赖链涉及的服务定 `sequential_dependent` 或 `cross_service_multi_step`；若服务范围都无法判断 → `unknown`。
- 纯本地任务（只用 shell/文件系统）按同样规则判定；任务文本只要求"计算并写出答案"等纯 LLM 推理、不涉及工具的步骤不计为工具调用。

## 6. 多维标签（tags）

可同时打多个标签；每个标签都要能在任务文本或辅助材料中找到依据。

| 标签 | 定义 |
|---|---|
| `information_retrieval` | 需要查询/读取/搜索/定位信息或对象（文件、数据库、API、代码、聊天记录、目录列表、查找用户等） |
| `state_modification` | 创建/修改/删除持久状态（文件、消息、issue、云资源、配置、代码、权限） |
| `cross_service` | 任务整体涉及 ≥2 个服务（按第 5 节服务定义，含 `local`），不论是否依赖 |
| `tool_discovery` | 需要先探索环境/文档来发现或定位工具、API、接口（如"找 API"、读 API 文档、探查可用工具） |
| `result_dependency` | 存在"前序输出决定后续调用"的依赖（与 complexity 第 3/4 级对应） |
| `environment_state_dependency` | 正确做法/输入依赖环境既有状态（既有数据、锁、他人回复、既有 issue 状态等），必须先探查才能行动 |
| `insufficient_info` | 现有材料不足以可靠判定某些维度（必须伴随 `complexity=unknown` 或 `review_status=needs_review`） |
| `content_generation` | 需要生成新内容（代码、文档、报告、图表、幻灯片、说明文本） |
| `human_interaction` | 需要与真人/模拟角色（NPC）对话：提问、索取信息、通知、等待回复 |
| `batch_repetition` | 对多个对象重复同类操作（批量/遍历） |
| `computation` | 任务核心包含计算/推理（数学、逻辑、统计、约束求解等） |

不变式（`check_annotations.py` 强制校验）：

- `complexity ∈ {sequential_dependent, cross_service_multi_step}` ⇒ `result_dependency ∈ tags`
- `complexity = cross_service_multi_step` ⇒ `cross_service ∈ tags`
- `complexity = independent_multi_call` ⇒ `result_dependency ∉ tags`
- `complexity = single_call` ⇒ `cross_service ∉ tags`、`batch_repetition ∉ tags`、`result_dependency ∉ tags`
- `complexity = unknown` ⇒ `insufficient_info ∈ tags`
- `review_status = needs_review` ⇔ `insufficient_info ∈ tags`

## 7. unknown 与"信息不足"的使用规则

- `complexity=unknown` 只用于：连"是否多次调用 / 是否存在依赖"都无可靠依据的情形。**禁止**因为"不知道确切调用次数"而滥用 unknown——等级衡量的是结构（依赖、服务跨度），不是次数。
- `insufficient_info` 标签与 `review_status=needs_review` 成对出现；已打该标签时，仍应尽量给出 domain/subdomain（领域通常可从文本判断），不确定的维度单独退化为 unknown。
- 不要为了"有值"而猜测；宁缺毋滥，`needs_review` 是合法终态。

## 8. 边界案例（容易混淆，供判例参考）

1. **find→act 是否算依赖**：算。`查找用户→发消息`、`列资源→打标签` 都是顺序依赖 → 至少 `sequential_dependent`。
2. **跨服务但无依赖**：例如只向两个服务分别写入独立内容 → `independent_multi_call`，但 `cross_service` 标签仍打。
3. **批量任务**：纯消息类批量（如 `pm-send-hello-message` 向频道发通知、`pm-send-notification-to-corresponding-user` 逐人私信）每条 find→act 链都在 RocketChat 内 → `sequential_dependent` + `batch_repetition`，**不**因人数多升级。但 `hr-mass-survey` 是「聊天收集回复 → 本地汇总成表格 → 上传 OwnCloud」，回复从 RocketChat 流入本地、本地产物又流入 OwnCloud，依赖链跨 rocketchat/local/owncloud → `cross_service_multi_step`（+ `batch_repetition`）。数量不是升级理由，跨服务依赖才是。
4. **纯本地与"已点名仓库克隆"**：`ds-sql-exercise` 是 3 条"查询→写文件"链，全在 `local` → `sequential_dependent`（写文件依赖查询结果），判定时写清理由。`sde-fix-factual-mistake`（任务文本已给出 `root/openhands`）克隆属本地步骤，链全在 local → `sequential_dependent`，但因数据来自 gitlab 远程，仍打 `cross_service` 标签；`sde-change-license-easy` 需要先从 gitlab wiki 搜索定位仓库 → gitlab 服务步骤计入依赖链 → `cross_service_multi_step`。
5. **任务文本很短但环境有埋伏**：`azure:delete_locked_resource` 文本只有一行"Delete the target key vault"，但 `gt_tools.json` 含 locks 与 resources 工具 → 环境里有删除锁，需要先查锁再删 → `cross_service_multi_step`（跨 `azure_locks` 与 `azure_resources`）+ `environment_state_dependency`；`review_status=inferred`。
6. **Azure codeonly**：`key2rbac_cosmosdb_codeonly` 等要改函数应用代码 → domain `cloud_infrastructure/app_deployment`，tags 加 `content_generation`；复杂度按"改码→部署→验证"的依赖链判定（通常 `cross_service_multi_step`）。
7. **TAC example**：`example.md` 是官方示例任务（清单、评测脚本、gt 工具俱全），按正常任务标注，不特殊处理。
8. **标签宽口径与等级窄口径**：`cross_service` 标签看"任务是否涉及 ≥2 个服务（含 local 与数据来源）"；`cross_service_multi_step` 等级看"依赖链上是否存在相邻步骤分属不同服务"。因此存在 `sequential_dependent` + `cross_service` 标签的合法组合（如已点名仓库克隆类任务）。
9. **同一服务往返但中间经本地**：`finance-budget-variance` 是"owncloud 下载 → 本地计算 → owncloud 上传"，链上相邻步骤 owncloud→local、local→owncloud 都跨服务边界 → `cross_service_multi_step`（两端服务相同不代表中间没跨边界）。
10. **聊天回复流入本地 vs LLM 自己算出来**：`pm-schedule-meeting-1` 的 conclusion.txt 内容来自 NPC 回复（RocketChat 输出流入本地）→ `cross_service_multi_step`；`admin-arrange-meeting-rooms` 写 /workspace/ans.txt 的内容是 LLM 依据任务文本算出的数字（非服务输出），且文件写入与 RocketChat 消息互不依赖 → `sequential_dependent`。判定时先问：这一步的输入是不是另一个服务的输出？

## 9. 标注流程要求（含并行分工）

1. 先读任务文件（必须）；判定复杂度/标签有疑问时，查 gt 工具集与评测脚本，并把实际查阅的文件记入 `evidence.files`。
2. 按本指南判定 domain → subdomain → complexity → tags → confidence → review_status。
3. 每条记录写清 `reason`；凡依赖辅助材料的结论，`review_status` 至少 `inferred`。
4. 只写自己分工范围内的 fragment 文件，不写最终 JSONL；不修改仓库任何既有文件。
5. 任务 ID 与文件 stem/目录名严格一致，避免错位。

## 10. 黄金示例

`tac:admin-arrange-meeting-rooms`（本数据集标准示例）：

```json
{"task_id": "tac:admin-arrange-meeting-rooms", "source": "the_agent_company", "task_path": "data/the_agent_company_tasks_fn_with_group/admin-arrange-meeting-rooms.md", "domain": "collaboration_communication", "subdomain": "meeting_coordination", "complexity": "sequential_dependent", "tags": ["computation", "information_retrieval", "state_modification", "human_interaction", "cross_service", "result_dependency"], "evidence": {"files": ["data/the_agent_company_tasks_fn_with_group/admin-arrange-meeting-rooms.md", "data/tac_eval_scripts/admin-arrange-meeting-rooms.py", "data/task_fn_matching_v1_manual.json"], "notes": "任务文本要求计算最少会议室数（纯推理、无工具），并经由 RocketChat 告知 Chen Xinyi、写入 /workspace/ans.txt；eval 脚本检查 ans.txt 与聊天记录两个检查点；gt 工具仅 RocketChat 三件（spotlight/sendMessage/im_create），文件写入为本地独立操作。"}, "reason": "核心是区间调度计算加双渠道交付；依赖链只在 RocketChat 内（查找用户→发消息），本地写文件独立，故 sequential_dependent；涉及 RocketChat 与本地环境，加 cross_service 标签。", "confidence": "high", "review_status": "direct_verified"}
```

`azure:auto_tag_resources`（Azure 标准示例）：

```json
{"task_id": "azure:auto_tag_resources", "source": "azure", "task_path": "azure_tasks/tasks/auto_tag_resources/task.md", "domain": "cloud_infrastructure", "subdomain": "resource_management", "complexity": "sequential_dependent", "tags": ["information_retrieval", "state_modification", "result_dependency", "environment_state_dependency", "batch_repetition"], "evidence": {"files": ["azure_tasks/tasks/auto_tag_resources/task.md", "azure_tasks/tasks/auto_tag_resources/gt_tools.json"], "notes": "任务文本要求给资源组内适用资源打 Category 标签；gt_tools 为 azure_resources 族两件工具（ListByResourceGroup 与 Tags_UpdateAtScope），揭示'先列后改'且在同一服务族内。"}, "reason": "需要先列出资源再逐一按类型打标签，两次调用有依赖且同属 azure_resources 工具族 → sequential_dependent；标签值取决于环境中资源类型 → environment_state_dependency；对多个资源重复打标 → batch_repetition。", "confidence": "high", "review_status": "inferred"}
```

> 说明：auto_tag_resources 的"先列后改"依赖由 gt_tools + 任务语义推断（任务文本未直接写"先列表"），故 `review_status=inferred`。
