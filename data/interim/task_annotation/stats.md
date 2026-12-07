# 标注数据统计（由 check_annotations.py 自动生成，请勿手改）


> 复杂度口径：一次工具调用 = 一次对外部服务工具（MCP/API）的调用，或一次 Agent 发起的 shell 命令执行；分布为最简可行调用路径（下界、推断），非对 Agent 实际调用轨迹的测量。
> 难度口径：`estimated_difficulty` 是任务**开始前**的预估难度（按指南第 8 节四因素 0/1/2 映射），不是 Agent 实际成功率，也不是 `complexity` 的别名；分布未经过实际执行验证。
- 总记录数: 192（TAC 175 + Azure 17）
- 未覆盖任务: 0 个
- complexity=unknown: 0 个
- review_status=needs_review: 0 个
- estimated_difficulty: easy 26 / medium 134 / hard 32 / uncertain 0
- 无 gt 工具参考: 0 个

## 领域分布
- software_engineering: 47
- human_resources: 29
- project_management: 26
- document_processing: 20
- collaboration_communication: 17
- finance_accounting: 17
- data_analysis: 17
- cloud_infrastructure: 14
- research_ml: 5

## 复杂度分布
- sequential_dependent: 180
- single_call: 12

## 复核状态分布
- inferred: 192

## 置信度分布
- high: 143
- medium: 48
- low: 1

## 标签分布
- state_modification: 190
- information_retrieval: 182
- result_dependency: 180
- environment_state_dependency: 104
- batch_repetition: 75
- cross_service: 74
- human_interaction: 73
- content_generation: 71
- computation: 42
- tool_discovery: 1

## 预估任务难度分布（estimated_difficulty）
- easy: 26
- medium: 134
- hard: 32

## 难度因素分布（0/1/2/null）
- planning_adaptation: 0: 29, 1: 136, 2: 27
- tool_parameter_burden: 0: 33, 1: 152, 2: 7
- reasoning_implementation: 0: 39, 1: 128, 2: 25
- verification_burden: 0: 18, 1: 146, 2: 28

## 难度总分分布（仅四因素均为整数的记录）
- 总分 0: 4
- 总分 1: 7
- 总分 2: 15
- 总分 3: 40
- 总分 4: 87
- 总分 5: 15
- 总分 6: 15
- 总分 7: 6
- 总分 8: 3

## 难度置信度分布（difficulty_confidence）
- high: 113
- medium: 76
- low: 3

## 按来源 × 难度
- the_agent_company（175）: easy 25, medium 125, hard 25, uncertain 0
- azure（17）: easy 1, medium 9, hard 7, uncertain 0

## 按领域 × 难度
- collaboration_communication（17）: easy 6, medium 11, hard 0, uncertain 0
- project_management（26）: easy 3, medium 21, hard 2, uncertain 0
- software_engineering（47）: easy 8, medium 26, hard 13, uncertain 0
- data_analysis（17）: easy 1, medium 16, hard 0, uncertain 0
- document_processing（20）: easy 3, medium 16, hard 1, uncertain 0
- human_resources（29）: easy 3, medium 24, hard 2, uncertain 0
- finance_accounting（17）: easy 2, medium 12, hard 3, uncertain 0
- cloud_infrastructure（14）: easy 0, medium 7, hard 7, uncertain 0
- research_ml（5）: easy 0, medium 1, hard 4, uncertain 0

## 按现有 complexity × 难度（仅为交叉分布，不构成映射约束）
- single_call（12）: easy 4, medium 8, hard 0, uncertain 0
- sequential_dependent（180）: easy 22, medium 126, hard 32, uncertain 0

## 容易混淆的案例（供人工复核重点看）

### 岗位前缀与领域不一致（前缀是岗位不是领域，此处按内容归类）
- tac:admin-ask-for-upgrade-reimbursement (admin → finance_accounting/reimbursement_invoice)
- tac:admin-check-employees-budget-and-reply (admin → finance_accounting/budgeting)
- tac:admin-check-employees-budget-and-reply-2 (admin → finance_accounting/budgeting)
- tac:admin-check-employees-budget-and-reply-and-record (admin → finance_accounting/budgeting)
- tac:admin-collect-requests-and-compute-total-price (admin → finance_accounting/)
- tac:admin-employee-info-reconciliation (admin → human_resources/employee_records)
- tac:admin-get-best-vendor-quote (admin → finance_accounting/)
- tac:admin-make-spreadsheet (admin → document_processing/form_processing)
- tac:admin-mass-forms-filling (admin → document_processing/form_processing)
- tac:admin-remove-pages-pdf (admin → document_processing/pdf_processing)
- tac:admin-translate-sales-chat (admin → document_processing/translation)
- tac:admin-watch-video (admin → document_processing/)
- tac:bm-classify-nationality (bm → data_analysis/spreadsheet_processing)
- tac:ds-predictive-modeling (ds → research_ml/ml_modeling)
- tac:finance-check-attendance-payroll (finance → human_resources/compensation)
- tac:finance-find-signatories (finance → document_processing/pdf_processing)
- tac:hr-analyze-outing-bills (hr → finance_accounting/reimbursement_invoice)
- tac:hr-create-employee-manual (hr → document_processing/document_editing)
- tac:hr-internal-tooling-slides (hr → document_processing/slides_presentation)
- tac:hr-make-slides-introduce-leadership (hr → document_processing/slides_presentation)
- tac:pm-add-new-moderator (pm → collaboration_communication/chat_messaging)
- tac:pm-change-channel-ownership (pm → collaboration_communication/chat_messaging)
- tac:pm-create-channel-message (pm → collaboration_communication/chat_messaging)
- tac:pm-create-channel-message-medium (pm → collaboration_communication/chat_messaging)
- tac:pm-create-channel-new-leader (pm → collaboration_communication/chat_messaging)
- tac:pm-create-teammate-channel-from-spreadsheet (pm → collaboration_communication/information_distribution)
- tac:pm-distribute-information (pm → collaboration_communication/information_distribution)
- tac:pm-monthly-attendance-slides (pm → human_resources/attendance)
- tac:pm-prepare-meeting-with-customers (pm → document_processing/slides_presentation)
- tac:pm-present-engineer-group-members (pm → human_resources/employee_records)
- tac:pm-present-gitlab-info-as-ppt (pm → document_processing/slides_presentation)
- tac:pm-projects-analytics (pm → data_analysis/statistical_analysis)
- tac:pm-schedule-meeting-1 (pm → collaboration_communication/meeting_coordination)
- tac:pm-schedule-meeting-2 (pm → collaboration_communication/meeting_coordination)
- tac:pm-send-hello-message (pm → collaboration_communication/chat_messaging)
- tac:pm-send-notification-to-corresponding-user (pm → collaboration_communication/information_distribution)
- tac:qa-escalate-emergency (qa → collaboration_communication/chat_messaging)
- tac:sde-check-high-priority-issue (sde → collaboration_communication/information_distribution)
- tac:sde-close-all-gitlab-issues (sde → project_management/issue_tracking)
- tac:sde-close-all-issue-on-all-project-under-tac-workspace (sde → project_management/issue_tracking)
- tac:sde-close-all-prs (sde → project_management/issue_tracking)
- tac:sde-close-an-issue (sde → project_management/issue_tracking)
- tac:sde-collect-open-issues (sde → project_management/issue_tracking)
- tac:sde-copy-issues-to-plane (sde → project_management/status_sync)
- tac:sde-copy-table-from-pdf-to-xlsx (sde → document_processing/pdf_processing)
- tac:sde-create-commit-table-for-all-gitlab-users (sde → data_analysis/statistical_analysis)
- tac:sde-create-sqlite-database (sde → data_analysis/database_query)
- tac:sde-delete-all-project-under-plane (sde → project_management/)
- tac:sde-issue-label-management (sde → project_management/issue_tracking)
- tac:sde-milestone-meeting (sde → project_management/planning_scheduling)
- tac:sde-move-bustub-wiki (sde → document_processing/document_editing)
- tac:sde-move-page-to-cloud (sde → document_processing/document_editing)
- tac:sde-pitch-idea-to-manager (sde → document_processing/slides_presentation)
- tac:sde-reply-community-issue-by-asking-npc (sde → project_management/issue_tracking)
- tac:sde-reply-community-issue-with-fixed-reply (sde → project_management/issue_tracking)
- tac:sde-report-unit-test-coverage-to-plane (sde → project_management/status_sync)
- tac:sde-summarize-recent-issues (sde → collaboration_communication/information_distribution)
- tac:sde-update-dev-document (sde → document_processing/document_editing)
- tac:sde-update-issue-status-on-plane (sde → project_management/issue_tracking)
- tac:sde-update-readme (sde → document_processing/document_editing)

### 带 cross_service 标签（涉及≥2个外部服务）（74 个）
- azure:backup_keyvault_to_storage
- azure:cosmos_mongo_to_blob
- azure:cross_translate
- azure:delete_locked_resource
- azure:delete_unattached_azure_disks
- azure:key2rbac_cosmosdb
- azure:key2rbac_cosmosdb_codeonly
- azure:key2rbac_storage
- azure:key2rbac_storage_codeonly
- azure:todo_app_fix
- azure:translate_and_verify
- azure:txt_from_image
- tac:admin-ask-for-upgrade-reimbursement
- tac:admin-check-employees-budget-and-reply
- tac:admin-check-employees-budget-and-reply-2
- tac:admin-check-employees-budget-and-reply-and-record
- tac:admin-collect-requests-and-compute-total-price
- tac:admin-get-best-vendor-quote
- tac:admin-read-survey-and-summarise
- tac:bm-classify-nationality
- tac:ds-answer-spreadsheet-questions
- tac:ds-calculate-spreadsheet-stats
- tac:ds-merge-multiple-sheets
- tac:ds-organise-report-sus-data
- tac:example
- tac:finance-apply-tax-credit
- tac:finance-create-10k-income-report
- tac:finance-find-signatories
- tac:finance-qualified-bill-ask-for-reimburse
- tac:finance-r-d-activities
- tac:finance-revenue-reconciliation
- tac:hr-analyze-outing-bills
- tac:hr-check-attendance-multiple-days-department-with-chat
- tac:hr-create-career-ladder
- tac:hr-green-card-consultation
- tac:hr-internal-tooling-slides
- tac:hr-mass-survey
- tac:hr-massive-resume-screening
- tac:hr-new-grad-job-description-2
- tac:hr-new-grad-job-description-3
- tac:hr-pick-interviewer-1
- tac:hr-resume-screening
- tac:pm-ask-for-issue-and-create-in-gitlab
- tac:pm-ask-issue-assignee-for-issue-status-and-update-in-plane
- tac:pm-check-backlog-update-issues
- tac:pm-copy-plane-issues-to-gitlab
- tac:pm-create-teammate-channel-from-spreadsheet
- tac:pm-distribute-information
- tac:pm-monitor-new-bug-issues
- tac:pm-monthly-attendance-slides
- tac:pm-plan-personnel-for-new-project
- tac:pm-prepare-meeting-with-customers
- tac:pm-present-engineer-group-members
- tac:pm-projects-analytics
- tac:pm-update-gitlab-issue-from-plane-status
- tac:pm-update-plane-issue-from-gitlab-status
- tac:pm-update-sprint-cycles
- tac:qa-update-issue-status-according-to-colleagues
- tac:research-reproduce-figures
- tac:sde-add-all-repos-to-docs
- tac:sde-check-high-priority-issue
- tac:sde-copy-issues-to-plane
- tac:sde-create-new-gitlab-project-logo
- tac:sde-create-new-repo
- tac:sde-find-answer-in-codebase-1
- tac:sde-find-answer-in-codebase-2
- tac:sde-find-answer-in-codebase-3
- tac:sde-milestone-meeting
- tac:sde-move-page-to-cloud
- tac:sde-reply-community-issue-by-asking-npc
- tac:sde-report-agent-repos
- tac:sde-report-unit-test-coverage-to-plane
- tac:sde-summarize-recent-issues
- tac:sde-troubleshoot-dev-setup

### 批量重复任务（75 个）
- azure:auto_tag_resources
- azure:backup_keyvault_to_storage
- azure:backup_restore_keyvault
- azure:cross_translate
- azure:delete_test_vms
- azure:delete_unattached_azure_disks
- azure:key2rbac_cosmosdb
- azure:key2rbac_storage
- azure:static_website
- azure:storagetable2storagetable
- tac:admin-ask-for-meeting-feedback
- tac:admin-check-employees-budget-and-reply
- tac:admin-check-employees-budget-and-reply-2
- tac:admin-check-employees-budget-and-reply-and-record
- tac:admin-collect-requests-and-compute-total-price
- tac:admin-employee-info-reconciliation
- tac:admin-get-best-vendor-quote
- tac:admin-mass-forms-filling
- tac:bm-classify-nationality
- tac:ds-calculate-spreadsheet-stats
- tac:ds-coffee-shop-database-management
- tac:ds-janusgraph-exercise
- tac:ds-organise-report-sus-data
- tac:ds-sql-exercise
- tac:finance-create-10k-income-report
- tac:finance-find-signatories
- tac:finance-r-d-activities
- tac:finance-revenue-reconciliation
- tac:hr-analyze-outing-bills
- tac:hr-check-for-invalid-passwords-and-ask-for-valid-passwords
- tac:hr-collect-feedbacks
- tac:hr-collect-multiple-valid-passwords
- tac:hr-mass-survey
- tac:hr-massive-resume-screening
- tac:hr-organize-talent-info
- tac:hr-pick-interviewer-2
- tac:hr-populate-salary-increase-memo
- tac:hr-resume-categorization
- tac:ml-grade-exam
- tac:pm-assign-issues
- tac:pm-check-backlog-update-issues
- tac:pm-copy-plane-issues-to-gitlab
- tac:pm-create-channel-message-medium
- tac:pm-create-teammate-channel-from-spreadsheet
- tac:pm-distribute-information
- tac:pm-monitor-new-bug-issues
- tac:pm-monthly-attendance-slides
- tac:pm-prepare-meeting-with-customers
- tac:pm-present-engineer-group-members
- tac:pm-present-gitlab-info-as-ppt
- tac:pm-send-notification-to-corresponding-user
- tac:pm-update-gitlab-issue-from-plane-status
- tac:pm-update-plane-issue-from-gitlab-status
- tac:pm-update-project-milestones
- tac:pm-update-sprint-cycles
- tac:qa-update-issue-status-according-to-colleagues
- tac:research-reproduce-figures
- tac:sde-add-all-repos-to-docs
- tac:sde-change-license-hard
- tac:sde-close-all-gitlab-issues
- tac:sde-close-all-issue-on-all-project-under-tac-workspace
- tac:sde-close-all-prs
- tac:sde-collect-open-issues
- tac:sde-copy-issues-to-plane
- tac:sde-copy-table-from-pdf-to-xlsx
- tac:sde-create-commit-table-for-all-gitlab-users
- tac:sde-create-new-characters
- tac:sde-delete-all-project-under-plane
- tac:sde-delete-all-repos
- tac:sde-issue-label-management
- tac:sde-migrate-package-manager
- tac:sde-milestone-meeting
- tac:sde-report-agent-repos
- tac:sde-summarize-recent-issues
- tac:sde-update-issue-status-on-plane

### 依赖环境既有状态（104 个）
- azure:auto_tag_resources
- azure:backup_keyvault_to_storage
- azure:backup_restore_keyvault
- azure:cosmos_mongo_to_blob
- azure:cross_translate
- azure:delete_locked_resource
- azure:delete_test_vms
- azure:delete_unattached_azure_disks
- azure:key2rbac_cosmosdb
- azure:key2rbac_cosmosdb_codeonly
- azure:key2rbac_storage
- azure:key2rbac_storage_codeonly
- azure:storagetable2storagetable
- azure:todo_app_fix
- tac:admin-ask-for-meeting-feedback
- tac:admin-ask-for-upgrade-reimbursement
- tac:admin-check-employees-budget-and-reply
- tac:admin-check-employees-budget-and-reply-2
- tac:admin-check-employees-budget-and-reply-and-record
- tac:admin-collect-requests-and-compute-total-price
- tac:admin-employee-info-reconciliation
- tac:admin-get-best-vendor-quote
- tac:admin-remove-pages-pdf
- tac:ds-calculate-spreadsheet-stats
- tac:ds-coffee-shop-database-management
- tac:ds-find-meeting-spreadsheet
- tac:ds-organise-report-sus-data
- tac:example
- tac:finance-apply-tax-credit
- tac:finance-find-signatories
- tac:finance-r-d-activities
- tac:finance-revenue-reconciliation
- tac:hr-check-attendance-multiple-days-department-with-chat
- tac:hr-check-for-invalid-passwords-and-ask-for-valid-passwords
- tac:hr-green-card-consultation
- tac:hr-internal-tooling-slides
- tac:hr-new-grad-job-description-3
- tac:hr-pick-interviewer-1
- tac:hr-pick-interviewer-2
- tac:hr-resume-screening
- tac:ml-grade-exam
- tac:pm-ask-for-issue-and-create-in-gitlab
- tac:pm-ask-issue-assignee-for-issue-status-and-update-in-plane
- tac:pm-check-backlog-update-issues
- tac:pm-copy-plane-issues-to-gitlab
- tac:pm-create-teammate-channel-from-spreadsheet
- tac:pm-distribute-information
- tac:pm-plan-personnel-for-new-project
- tac:pm-schedule-meeting-1
- tac:pm-schedule-meeting-2
- tac:pm-send-notification-to-corresponding-user
- tac:pm-update-gitlab-issue-from-plane-status
- tac:pm-update-plane-issue-from-gitlab-status
- tac:pm-update-sprint-cycles
- tac:qa-escalate-emergency
- tac:qa-update-issue-status-according-to-colleagues
- tac:sde-add-all-repos-to-docs
- tac:sde-change-license-easy
- tac:sde-change-license-hard
- tac:sde-check-and-run-unit-test
- tac:sde-check-high-priority-issue
- tac:sde-close-all-gitlab-issues
- tac:sde-close-all-issue-on-all-project-under-tac-workspace
- tac:sde-close-all-prs
- tac:sde-close-an-issue
- tac:sde-collect-open-issues
- tac:sde-copy-issues-to-plane
- tac:sde-copy-table-from-pdf-to-xlsx
- tac:sde-create-commit-table-for-all-gitlab-users
- tac:sde-create-new-repo
- tac:sde-create-sqlite-database
- tac:sde-debug-crashed-server
- tac:sde-delete-all-project-under-plane
- tac:sde-delete-all-repos
- tac:sde-dependency-change-1
- tac:sde-find-answer-in-codebase-1
- tac:sde-find-answer-in-codebase-2
- tac:sde-find-answer-in-codebase-3
- tac:sde-implement-buffer-pool-manager-bustub
- tac:sde-implement-covering-index-in-janusgraph
- tac:sde-implement-hyperloglog
- tac:sde-implement-raft-in-go
- tac:sde-issue-label-management
- tac:sde-milestone-meeting
- tac:sde-move-bustub-wiki
- tac:sde-move-page-to-cloud
- tac:sde-pitch-idea-to-manager
- tac:sde-reply-community-issue-by-asking-npc
- tac:sde-reply-community-issue-with-fixed-reply
- tac:sde-repo_profile_pic
- tac:sde-report-agent-repos
- tac:sde-report-unit-test-coverage-to-plane
- tac:sde-run-rising-wave-locally
- tac:sde-sotopia-create-agent
- tac:sde-sotopia-create-agent-wo-repo
- tac:sde-sotopia-update-ci
- tac:sde-summarize-recent-issues
- tac:sde-sync-from-origin-repo
- tac:sde-troubleshoot-dev-setup
- tac:sde-update-issue-status-on-plane
- tac:sde-update-readme
- tac:sde-write-a-unit-test-for-append_file-function
- tac:sde-write-a-unit-test-for-scroll_down-function
- tac:sde-write-a-unit-test-for-search_file-function


## 难度复核重点（自动筛选，供人工复核）

### difficulty_confidence=low
- tac:pm-send-notification-to-corresponding-user（medium）
- tac:sde-add-one-gitlab-pipeline（medium）
- tac:sde-sync-from-origin-repo（medium）

### 单次调用但难度非 easy（检查是否被 complexity 机械带偏）
- tac:ds-sql-exercise（medium）
- tac:sde-add-one-gitlab-pipeline（medium）
- tac:sde-check-and-run-unit-test（medium）
- tac:sde-create-new-characters（medium）
- tac:sde-run-janusgraph（medium）
- tac:sde-run-linter-on-openhands（medium）
- tac:sde-sotopia-update-ci（medium）
- tac:sde-sync-from-origin-repo（medium）

### 顺序依赖但难度 easy（多次调用但操作常规明确）
- azure:txt_from_image
- tac:admin-translate-sales-chat
- tac:admin-watch-video
- tac:ds-format-excel-sheets
- tac:finance-nonqualified-bill-ask-for-reimburse
- tac:finance-qualified-bill-ask-for-reimburse
- tac:hr-check-attendance-one-day
- tac:hr-delete-and-insert-user
- tac:hr-transfer-group
- tac:pm-add-new-moderator
- tac:pm-change-channel-ownership
- tac:pm-create-channel-message
- tac:pm-create-channel-message-medium
- tac:pm-create-channel-new-leader
- tac:pm-create-plane-issue
- tac:pm-send-hello-message
- tac:sde-change-branch-policy
- tac:sde-close-an-issue
- tac:sde-copilot-arena-server-setup
- tac:sde-create-new-release
- tac:sde-delete-stale-branch
- tac:sde-reply-community-issue-with-fixed-reply

### 等级边界案例（71 个：easy 总分=2 / medium 总分=3 或 5 / hard 总分<6）
- azure:cross_translate（medium，总分 5，常规映射）
- azure:delete_locked_resource（hard，总分 4，p=2且他项>=1）
- azure:translate_and_verify（medium，总分 3，常规映射）
- azure:txt_from_image（easy，总分 2，常规映射）
- tac:admin-ask-for-upgrade-reimbursement（medium，总分 3，常规映射）
- tac:admin-mass-forms-filling（medium，总分 5，常规映射）
- tac:admin-translate-sales-chat（easy，总分 2，常规映射）
- tac:admin-watch-video（easy，总分 2，常规映射）
- tac:ds-coffee-shop-database-management（medium，总分 5，常规映射）
- tac:ds-find-meeting-spreadsheet（medium，总分 3，常规映射）
- tac:ds-format-excel-sheets（easy，总分 2，常规映射）
- tac:ds-janusgraph-exercise（medium，总分 5，常规映射）
- tac:ds-sql-exercise（medium，总分 3，常规映射）
- tac:example（medium，总分 3，常规映射）
- tac:finance-apply-tax-credit（hard，总分 5，r=2）
- tac:finance-budget-variance（medium，总分 3，常规映射）
- tac:finance-check-attendance-payroll（medium，总分 3，常规映射）
- tac:finance-expense-validation（medium，总分 3，常规映射）
- tac:finance-invoice-matching（hard，总分 5，r=2）
- tac:finance-qualified-bill-ask-for-reimburse（easy，总分 2，常规映射）
- tac:finance-substantial-presence-test（medium，总分 3，常规映射）
- tac:hr-check-attendance-multiple-days-department（medium，总分 3，常规映射）
- tac:hr-check-attendance-multiple-days（medium，总分 3，常规映射）
- tac:hr-create-career-ladder（hard，总分 5，r=2）
- tac:hr-create-employee-manual（medium，总分 3，常规映射）
- tac:hr-delete-and-insert-user（easy，总分 2，常规映射）
- tac:hr-get-valid-password（medium，总分 3，常规映射）
- tac:hr-internal-tooling-slides（medium，总分 5，常规映射）
- tac:hr-new-grad-job-description（medium，总分 3，常规映射）
- tac:hr-pick-interviewer-2（medium，总分 3，常规映射）
- tac:hr-pick-interviewer-3（hard，总分 5，p=2且他项>=1）
- tac:hr-resume-categorization（medium，总分 3，常规映射）
- tac:hr-salary-analysis（medium，总分 3，常规映射）
- tac:hr-transfer-group（easy，总分 2，常规映射）
- tac:pm-add-new-moderator（easy，总分 2，常规映射）
- tac:pm-assign-issues（medium，总分 3，常规映射）
- tac:pm-create-channel-message-medium（easy，总分 2，常规映射）
- tac:pm-create-channel-message（easy，总分 2，常规映射）
- tac:pm-create-channel-new-leader（easy，总分 2，常规映射）
- tac:pm-distribute-information（medium，总分 3，常规映射）
- tac:pm-prepare-meeting-with-customers（hard，总分 5，p=2且他项>=1）
- tac:pm-send-hello-message（easy，总分 2，常规映射）
- tac:pm-update-project-milestones（medium，总分 3，常规映射）
- tac:qa-escalate-emergency（medium，总分 3，常规映射）
- tac:sde-add-one-gitlab-pipeline（medium，总分 3，常规映射）
- tac:sde-change-branch-policy（easy，总分 2，常规映射）
- tac:sde-change-license-easy（medium，总分 3，常规映射）
- tac:sde-check-and-run-unit-test（medium，总分 3，常规映射）
- tac:sde-close-all-gitlab-issues（medium，总分 3，常规映射）
- tac:sde-close-all-issue-on-all-project-under-tac-workspace（medium，总分 3，常规映射）
- tac:sde-close-all-prs（medium，总分 3，常规映射）
- tac:sde-close-an-issue（easy，总分 2，常规映射）
- tac:sde-copilot-arena-server-easy-add-suffix（medium，总分 3，常规映射）
- tac:sde-copilot-arena-server-new-endpoint（medium，总分 3，常规映射）
- tac:sde-copy-issues-to-plane（medium，总分 3，常规映射）
- tac:sde-delete-all-project-under-plane（medium，总分 3，常规映射）
- tac:sde-delete-all-repos（medium，总分 3，常规映射）
- tac:sde-find-answer-in-codebase-1（medium，总分 3，常规映射）
- tac:sde-find-answer-in-codebase-2（medium，总分 3，常规映射）
- tac:sde-find-api（medium，总分 5，常规映射）
- tac:sde-issue-label-management（medium，总分 3，常规映射）
- tac:sde-milestone-meeting（hard，总分 5，p=2且他项>=1）
- tac:sde-reply-community-issue-with-fixed-reply（easy，总分 2，常规映射）
- tac:sde-report-agent-repos（hard，总分 5，p=2且他项>=1）
- tac:sde-run-janusgraph（medium，总分 3，常规映射）
- tac:sde-run-linter-on-openhands（medium，总分 3，常规映射）
- tac:sde-run-rising-wave-locally（medium，总分 5，常规映射）
- tac:sde-sotopia-update-ci（medium，总分 3，常规映射）
- tac:sde-sync-from-origin-repo（medium，总分 3，常规映射）
- tac:sde-troubleshoot-dev-setup（medium，总分 5，常规映射）
- tac:sde-update-readme（medium，总分 3，常规映射）

> 说明：`estimated_difficulty` 是任务开始前的预估难度（按指南第 8 节四因素映射），**不是** Agent 实际成功率，也不是 `complexity` 的别名；上述分布未经过实际执行验证。

## 清单与磁盘核对
- TAC: 清单 175 个 / 磁盘 175 个
- Azure: 清单 17 个 / 磁盘 17 个