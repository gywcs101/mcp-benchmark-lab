# mcp-benchmark-lab

面向「海量 MCP 工具」场景的模型工具调用能力评测研究仓库。以 **TheMCPCompany** 为基线，开展多模型评测、任务分类与扩展、工具检索实验。

| 项 | 内容 |
|---|---|
| 组别 | 中山大学软件工程学院 · 软工中级实训 第 15 组 |
| 指导老师 / 助教 | 郭伟斌 / 刘思聪 |
| 上游基线 | [TheMCPCompany](https://github.com/Reza-esfandiarpoor/the-mcp-company)（arXiv:2510.19286，18,505 工具 / 192 任务） |
| 权威进度文档 | [`docs/research/baseline/2026-11-27-progress.pdf`](docs/research/baseline/2026-11-27-progress.pdf) |
| 阅读周项目（独立仓库） | [research-evidence-hub](https://github.com/triseven08/research-evidence-hub) |

> 口径约定：涉及规模与成绩的数字必须注明来源——**代码复核 / 运行时统计 / 论文自报**三者不可混用。当前基线的 18,505 与 32.8%–69.7% 召回率均为论文自报或运行时现算，仓库内无静态清单可复核。

## 目录结构

```
mcp-benchmark-lab/
├── docs/          文档：双周报、任务文档、调研与会议归档
│   ├── biweekly/  每期一份 YYYY-MM-DD.md（模板见该目录 README）
│   ├── tasks/     任务分类规范、任务扩展设计、标注指南与核对记录
│   └── research/  调研报告、会议记录、权威进度文档
├── scripts/       各类可执行脚本
│   ├── annotation/ 任务标注：校验、Excel 导出、依赖
│   ├── env/        环境与工具可用性检查（check_env 一类）
│   └── benchmark/  benchmark 部署、试跑、结果汇总
├── tools/          工具配置与调用接口
│   ├── gateway/    网关接口约定（find_tools / call 一类）
│   └── configs/    MCP server 配置、工具清单快照
├── models/         模型清单与下载/部署说明（权重不入库）
└── data/           数据
    ├── raw/        原始数据（benchmark 源码、任务清单、工具清单）
    └── interim/    中间结果（标注数据集、统计、评测输出）
```

各目录均有 `README.md` 说明用途与入库规则，新增文件前先看一眼。

## 快速开始

```bash
git clone https://github.com/gywcs101/mcp-benchmark-lab.git
cd mcp-benchmark-lab

pip install -r scripts/annotation/requirements.txt
python scripts/annotation/check_annotations.py          # 校验标注数据集 + 生成统计
python scripts/annotation/generate_xlsx.py              # 由 jsonl 生成审阅用 xlsx
```

标注脚本需要上游 benchmark 源码才能做「任务清单 ↔ 磁盘 ↔ 标注」三方核对。把它 clone 到 `data/raw/the-mcp-company/`，或指定任意路径：

```bash
# macOS / Linux
export MCP_BENCH_SRC=/path/to/TheMCPCompany-src
# Windows PowerShell
$env:MCP_BENCH_SRC="D:\path\to\TheMCPCompany-src"
```

未设置时脚本仍可跑通 JSONL 自身的字段与不变式校验，但会跳过文件存在性核对并给出提示。

## 协作规范

**分支**

- `main` 为唯一主干，不直接 push。
- 每人 `feature/<姓名拼音>-<主题>`，例如 `feature/linhaoyang-tool-env-check`。
- 完成即开 PR 合入 `main`；PR 描述写清「改了什么 / 怎么验证 / 影响谁」。
- 旧分支 `yaohuaiyu/task_annotation` 保留作标注工作的历史记录，不再在其上继续开发。

**提交信息**

`type(scope): 摘要`，类型取 `feat / fix / data / docs / chore / refactor / test`。

```
data(annotation): 补全 192 条任务的 tool_discovery 标签
fix(gateway): 修正 find_tools 的 top-k 默认值
docs(biweekly): 新增 2026-12-07 双周报
```

**大文件**

- 模型权重、Docker 镜像、benchmark 源码副本**一律不入库**（`.gitignore` 已挡）。
- 单个文件超过 20 MB 先群里问一句，不要直接 commit。
- 数据集用「脚本 + 元信息 + 校验和」替代原始大文件。

**双周报**

每期一个文件 `docs/biweekly/YYYY-MM-DD.md`（日期取本期截止日），固定五节：本期进展 / 阻塞点 / 下期计划 / 风险 / 产出链接。模板与期次索引见 [`docs/biweekly/README.md`](docs/biweekly/README.md)。

## 当前分工与产物落点

| 成员 | 负责 | 产物应落在 |
|---|---|---|
| 吴兆临 | benchmark 部署与试跑 | `scripts/benchmark/`、`data/interim/`、`models/` |
| 姚怀宇 | 现有任务分类 | `data/interim/task_annotation/`、`docs/tasks/` |
| 区盛熙 | 网关 | `tools/gateway/` |
| 林昊洋 | 工具、账号、外部依赖 | `scripts/env/`、`tools/configs/` |
| 杨弘安 | 新增任务设计与构造 | `docs/tasks/`、`data/interim/` |
| 林泽明 | 双周报与仓库维护 | `docs/biweekly/`、仓库根 |
