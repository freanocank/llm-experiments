# interpretability — 所属实验的子批次或辅助材料；具体内容见本目录文件说明

[English](README.md) | 中文

<!-- directory-readme: v1 -->

所属实验的子批次或辅助材料；具体内容见本目录文件说明。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 子目录

- [document_before/](document_before/README.md) — 所属实验的子批次或辅助材料；具体内容见本目录文件说明。

- [figures/](figures/README_ZH.md) — 图表及可编辑图源。

## 本目录文件

- [ace_case.csv](ace_case.csv) — 该批次的逐项或汇总结果表；列名保存在文件首行。字段包括：`model`, `term`, `condition`, `completed_blocks`, `margin`, `final_output_margin`。

- [ace_walkthrough.py](ace_walkthrough.py) — 脚本；作者说明：读现有7B干预结果，演示恢复比例为什么不等于答对；无需加载模型。。

- [ace_walkthrough.stdout.txt](ace_walkthrough.stdout.txt) — 已保存的标准输出。

- [analyze.py](analyze.py) — 复算所属批次的指标与检查项。

- [analyze.stdout.txt](analyze.stdout.txt) — 已保存的标准输出。

- [build_report.py](build_report.py) — 从已有分析结果构建本批次报告。

- [document_changes.json](document_changes.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。

- [early_late_signs.csv](early_late_signs.csv) — 该批次的逐项或汇总结果表；列名保存在文件首行。字段包括：`model`, `condition`, `threshold`, `n`, `final_negative`, `earlier_positive_final_negative`。

- [figures_manifest.json](figures_manifest.json) — 所属运行、来源或交付内容的身份与追溯信息。

- [final_output_contrasts.csv](final_output_contrasts.csv) — 该批次的逐项或汇总结果表；列名保存在文件首行。字段包括：`model`, `comparison`, `n`, `mean`, `median`, `sd`。

- [final_validation.json](final_validation.json) — 已保存的检查项与结果；不是新的验证执行。字段包括：`independent_key_claim_checks`, `source_and_manifest_hashes_unchanged`, `figure_table_bindings_verified`, `local_links_valid`, `plot_stderr_empty`, `model_inference_run_this_analysis`。

- [lens_conditions.csv](lens_conditions.csv) — 该批次的逐项或汇总结果表；列名保存在文件首行。字段包括：`model`, `condition`, `completed_blocks`, `n`, `mean`, `median`。

- [lens_contrasts.csv](lens_contrasts.csv) — 该批次的逐项或汇总结果表；列名保存在文件首行。字段包括：`model`, `comparison`, `completed_blocks`, `n`, `mean`, `median`。

- [lens_per_term.csv](lens_per_term.csv) — 该批次的逐项或汇总结果表；列名保存在文件首行。字段包括：`model`, `term`, `condition`, `completed_blocks`, `margin`。

- [patch_contrasts.csv](patch_contrasts.csv) — 该批次的逐项或汇总结果表；列名保存在文件首行。字段包括：`model`, `completed_blocks`, `comparison`, `n`, `mean`, `median`。

- [patch_modes.csv](patch_modes.csv) — 该批次的逐项或汇总结果表；列名保存在文件首行。字段包括：`model`, `completed_blocks`, `raw_layer`, `mode`, `n`, `mean`。

- [patch_per_term.csv](patch_per_term.csv) — 该批次的逐项或汇总结果表；列名保存在文件首行。字段包括：`model`, `term`, `completed_blocks`, `mode`, `donor_term`, `shift`。

- [plot.py](plot.py) — 从保存结果制作静态研究图。

- [plot.stderr.txt](plot.stderr.txt) — 已保存的错误／诊断输出。

- [plot.stdout.txt](plot.stdout.txt) — 已保存的标准输出。

- [sensitivity.csv](sensitivity.csv) — 该批次的逐项或汇总结果表；列名保存在文件首行。字段包括：`model`, `completed_blocks`, `scope`, `comparison`, `n`, `mean`。

- [verification.json](verification.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`checked_at`, `checks`, `sources`, `protected_files_unchanged`, `dataset_sha256`, `analysis_script_sha256`。

- [研究目的与机制证据.md](%E7%A0%94%E7%A9%B6%E7%9B%AE%E7%9A%84%E4%B8%8E%E6%9C%BA%E5%88%B6%E8%AF%81%E6%8D%AE.md) — 说明、分析或历史文档；按所属目录和正文区分。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

本目录材料需要结合所属实验的计划、来源与报告阅读。此 README 是后补的目录说明，不是重新运行或验证结果的记录。

[返回上一级说明](../README_ZH.md)
