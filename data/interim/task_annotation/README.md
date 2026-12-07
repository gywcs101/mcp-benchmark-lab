# data/interim/task_annotation/ — 任务标注数据集

维护人：姚怀宇。标注契约见 [`docs/tasks/annotation-guidelines.md`](../../../docs/tasks/annotation-guidelines.md)，工具见 [`scripts/annotation/`](../../../scripts/annotation/)。

## 文件说明

| 文件 | 性质 | 是否手改 |
|---|---|---|
| `task_annotations.jsonl` | **权威标注数据**（192 条） | 否，由 `--build` 合并生成 |
| `fragments/*.jsonl` | 分片标注（7 个：azure / gold / tac_a–e） | 是，改这里 |
| `task_annotations.xlsx` | 审阅用 Excel | 否，由脚本生成 |
| `stats.md` | 自动生成的统计报告 | 否 |

改标注的正确姿势：改 `fragments/` → 跑 `python scripts/annotation/check_annotations.py --build` → 跑 `generate_xlsx.py` → 一起提交。

## 当前覆盖度（2026-12-07，v4 定稿）

- 任务：192 条全覆盖（TAC 175 + Azure 17），无未覆盖、无 `unknown`。
- 领域：软件工程 47 / 人力资源 29 / 项目管理 26 / 文档处理 20 / 协作沟通 17 / 财务 17 / 数据分析 17 / 云基础设施 14 / 科研 5。
- 复杂度：`sequential_dependent` 180、`single_call` 12。
- 预估难度：`easy` 26、`medium` 134、`hard` 32、`uncertain` 0。评级依据见标注指南第 8 节。
- 复核：`review_status` 全部为 `inferred`（无 `direct_verified`）；置信度 high 143 / medium 48 / low 1。
- 明显缺口：`tool_discovery` 标签仅 1 条，检索难度维度基本未标注。

## 校验前置

三方核对（任务清单 ↔ 磁盘文件 ↔ 标注）需要上游源码：

```bash
export MCP_BENCH_SRC=/path/to/TheMCPCompany-src
```

未设置时只校验 JSONL 自身，跳过文件存在性检查。
