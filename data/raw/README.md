# data/raw/ — 原始数据（不入库）

本目录内容被 `.gitignore` 忽略，只有本 README 会进仓库。

## 该放什么

上游 benchmark 源码副本，按来源建子目录：

```
data/raw/
└── the-mcp-company/
    ├── data/
    │   ├── the_agent_company_tasks_fn_with_group/   # 175 个任务 md
    │   ├── tac_task_list.md
    │   ├── task_fn_matching_v1_manual.json          # 每任务的 Oracle 工具映射
    │   └── tac_eval_scripts/                        # 175 个评分脚本
    ├── mcp_servers/                                 # 网关与各 server 实现
    ├── azure_tasks/tasks/                           # 17 个 Azure 任务
    └── OpenHands/                                   # agent 配置与批量评测入口
```

## 获取方式

```bash
cd data/raw
git clone https://github.com/Reza-esfandiarpoor/the-mcp-company.git the-mcp-company
# 记录 commit，便于复现
git -C the-mcp-company rev-parse HEAD
```

clone 下来的 commit 写进当期双周报的「产出链接」一节。

## 注意

- 标注数据集里的 `task_path` 是**相对上游仓库根目录**的路径，不是相对本仓库。脚本通过 `MCP_BENCH_SRC` 解析，见 `scripts/annotation/README.md`。
- Azure 相关任务需要真实云账号与费用，第三方难复现，试跑阶段优先排除。
