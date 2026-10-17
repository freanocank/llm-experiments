# scripts — 运行、分析及材料构建工具

[English](README.md) | 中文

<!-- directory-readme: v1 -->

运行、分析及材料构建工具。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 本目录文件

- [build_deliverables.py](build_deliverables.py) — 历史文章构建脚本，仅保留来源记录；独立文章计划已取消。

- [manuscript.template.md](manuscript.template.md) — 文章构建脚本使用的稿件模板。

- [plot_results.py](plot_results.py) — 从已验证长度记录制作图表。

- [reproduce.py](reproduce.py) — 复制已冻结输入到新目录，显式参数才启动复跑。

- [review_outputs.py](review_outputs.py) — 查看完整输出中的不同片段，辅助人工复核。

- [write_report.py](write_report.py) — 从保存结果构建技术说明报告。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

先按文件用途区分输入准备、模型运行、离线分析与报告制作。直接执行旧脚本可能加载模型或写入原批次；需要复跑时使用新的运行目录。

2026-10-17 已取消示例数量专题的独立文章。build_deliverables.py 与 manuscript.template.md 保留为历史来源；其原 article/ 输出目录已删除。

[返回上一级说明](../README_ZH.md)
