# code — 本批次的执行与分析代码

[English](README.md) | 中文

<!-- directory-readme: v1 -->

本批次的执行与分析代码。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 本目录文件

- [report.py](report.py) — Python 工具；具体职责需结合代码确认。

- [score_candidates.py](score_candidates.py) — 脚本；作者说明：Recompute exact continuation scores without inserted spaces, no quantization.。

- [supervise.py](supervise.py) — 脚本；作者说明：Local serial experiment supervisor. No remote service, spending or downloads.。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

先按文件用途区分输入准备、模型运行、离线分析与报告制作。直接执行旧脚本可能加载模型或写入原批次；需要复跑时使用新的运行目录。

[返回上一级说明](../README_ZH.md)
