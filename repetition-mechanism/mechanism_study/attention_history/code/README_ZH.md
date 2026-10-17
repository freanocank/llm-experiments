# code — 本批次的执行与分析代码

[English](README.md) | 中文

<!-- directory-readme: v1 -->

本批次的执行与分析代码。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 本目录文件

- [analyze.py](analyze.py) — 复算所属批次的指标与检查项。

- [build_report.py](build_report.py) — 从已有分析结果构建本批次报告。

- [routing.py](routing.py) — 控制注意力读取哪些历史位置。

- [run.py](run.py) — 执行所属批次的模型实验。

- [test_routing.py](test_routing.py) — 无需模型的历史位置屏蔽边界与数量检查。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

先按文件用途区分输入准备、模型运行、离线分析与报告制作。直接执行旧脚本可能加载模型或写入原批次；需要复跑时使用新的运行目录。

[返回上一级说明](../README.md)
