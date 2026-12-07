# data/ — 数据区

只分两层，别自己加第三层：

| 目录 | 定义 | 谁写 |
|---|---|---|
| `raw/` | 原始数据，**只读不修改** | 由上游同步而来 |
| `interim/` | 我们的加工结果：标注、统计、评测输出 | 各自脚本产出 |

## 同名冲突的处理

- 同一份数据出现多版本时，用日期或版本后缀，不要覆盖：`task_annotations.jsonl` → `task_annotations-v3.jsonl`。
- 权威版本在对应子目录的 `README.md` 里写清「哪个文件算数」。

## 入库规则

| 类型 | 是否入库 | 说明 |
|---|---|---|
| 上游 benchmark 源码副本 | 否 | 放 `raw/` 但被 `.gitignore` 挡住，本地 clone |
| 标注数据集（jsonl/xlsx）< 5 MB | 是 | `interim/task_annotation/` 已入库 |
| 评测轨迹 / 日志 | 视大小 | 小样本入库，全量放集群并在 README 留路径 |
| 模型权重、镜像 | 否 | 见 `models/README.md` |

## 为什么 `raw/` 只读

上游会变（server 下线、schema 改动、镜像换 tag）。`raw/` 一旦被就地修改，所有基于它的结果都无法复现。要修数据，写到 `interim/` 并说明来源与变换。
