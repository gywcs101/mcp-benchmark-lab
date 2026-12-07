# scripts/annotation/ — 任务标注工具

维护人：姚怀宇。数据集在 [`data/interim/task_annotation/`](../../data/interim/task_annotation/)，标注契约见 [`docs/tasks/annotation-guidelines.md`](../../docs/tasks/annotation-guidelines.md)。

## 安装

```bash
pip install -r scripts/annotation/requirements.txt
```

## 用法

```bash
# 1) 由 fragments/*.jsonl 合并出权威数据集，并校验、生成统计
python scripts/annotation/check_annotations.py --build

# 2) 只校验现有数据集（不重建）
python scripts/annotation/check_annotations.py

# 3) 由 jsonl 生成审阅用 Excel
python scripts/annotation/generate_xlsx.py
# 或指定输入输出
python scripts/annotation/generate_xlsx.py data/interim/task_annotation/task_annotations.jsonl out.xlsx
```

## 路径约定

| 路径 | 说明 |
|---|---|
| `data/interim/task_annotation/task_annotations.jsonl` | 权威标注数据（合并产物，勿手改） |
| `data/interim/task_annotation/fragments/*.jsonl` | 分片标注，`--build` 的唯一输入 |
| `data/interim/task_annotation/task_annotations.xlsx` | 审阅用导出 |
| `data/interim/task_annotation/stats.md` | 自动生成的统计报告，勿手改 |

涉及上游 benchmark 文件的核对（任务清单 ↔ 磁盘 ↔ 标注三方比对）需要源码：

```bash
export MCP_BENCH_SRC=/path/to/TheMCPCompany-src   # Windows: $env:MCP_BENCH_SRC="..."
```

未设置时，脚本只校验 JSONL 自身（字段、词汇表、不变式），并跳过文件存在性核对，会打印提示。

## 注意

- `stats.md`、`task_annotations.jsonl` 均为生成物；要改内容请改 `fragments/` 后重跑 `--build`。
- 标注口径变更必须同步升 `annotation-guidelines.md` 的版本号。
