# 游戏术语义项与语境实验

[English](README.md) | 中文

<!-- directory-readme: v1 -->

[四次译文相同后，换一组示例还会变吗？](results/runner_up_20261212/README_ZH.md) · [96 个新词的逐句结果](results/runner_up_20261212/outcomes.csv)

[60 个新词的检验](results/alert_transfer_20261212/README_ZH.md) · [monitor 案例和研究报告](results/alert_transfer_20261212/研究报告.md) · [逐句记录](results/alert_transfer_20261212/outcomes.csv)

研究同一英文游戏术语在不同语境中的词义选择，保存数据构造、模型评分与生成、干预、历史复验和人工审核说明。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 子目录

- `.venv/` — 本机 Python 环境；不展开安装依赖。

- [data/](data/README_ZH.md) — 原始术语、语境与构造后的实验输入。

- [docs/](docs/README_ZH.md) — 教学、方法说明与历史文档。

- [outputs/](outputs/README_ZH.md) — 评阅材料的可用范围。

- [results/](results/README_ZH.md) — 各批次结果及其证据。

- [scripts/](scripts/README_ZH.md) — 术语实验运行、评分、分析、下载及历史修复工具。

- [tests/](tests/README_ZH.md) — 程序检查；部分实验测试会加载模型。

## 本目录文件

- [.gitignore](.gitignore) — Git 忽略规则，保留文本证据并排除本机材料。

- [HANDOFF.md](HANDOFF.md) — 接手说明与任务边界。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

先在 `docs/` 理解研究问题和指标；`data/` 保存输入，`scripts/` 保存构造、运行和分析代码，`results/` 按批次保存输出与证据，`outputs/` 保存人工审核工作簿。脚本编号不表示应该依次全部执行。候选得分、自然生成和人工语义审核是不同的结果。

[返回上一级说明](../.project/README_ZH.md)
