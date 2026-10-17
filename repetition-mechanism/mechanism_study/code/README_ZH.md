# code — 本批次的执行与分析代码

[English](README.md) | 中文

<!-- directory-readme: v1 -->

本批次的执行与分析代码。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 本目录文件

- [analyze.py](analyze.py) — 复算所属批次的指标与检查项。

- [audit_old.py](audit_old.py) — 审计早期输出，不加载模型。

- [build_report.py](build_report.py) — 从已有分析结果构建本批次报告。

- [common.py](common.py) — 来源指纹、词元循环及位置处理工具。

- [compare_cached_trace.py](compare_cached_trace.py) — 比较同一词元历史下保存的计算路径读数。

- [engine.py](engine.py) — 逐位置观测与内部状态干预的执行器。

- [experiments.py](experiments.py) — 已登记的观测、停止与循环对照方案。

- [freeze.py](freeze.py) — 冻结行为实验来源并确认资源释放。

- [plot.py](plot.py) — 从保存结果制作静态研究图。

- [run.py](run.py) — 执行所属批次的模型实验。

- [test_common.py](test_common.py) — 无需模型的循环检测检查：最短周期、边界、结束词元与非循环样例。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

先按文件用途区分输入准备、模型运行、离线分析与报告制作。直接执行旧脚本可能加载模型或写入原批次；需要复跑时使用新的运行目录。

[返回上一级说明](../README_ZH.md)
