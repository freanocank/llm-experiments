# support 机制追查：联合替换与三轮汇总

2026-10-16。62/62条生成完成，793/793项独立程序校验通过。

- [三轮研究报告](REPORT.md)：输入示例、完整站点扫描、联合替换的发现和解释。
- [概览图PNG](analysis/support_mechanism_overview.png)、[可编辑SVG](analysis/support_mechanism_overview.svg)。
- [冻结设计](frozen/design.json)、[冻结条件](frozen/patches.jsonl)。
- [原始结果](runs/qwen7b_base_plain/records.jsonl)、[运行身份](runs/qwen7b_base_plain/records.run.json)、[状态](status.json)。
- [全部16组合](analysis/all_combinations.csv)、[分析JSON](analysis/summary.json)、[独立程序验收](evidence/independent_verification.json)。
- 前序：[首轮52项](../support_mechanism_20261016/REPORT.md)、[扫描298项](../support_mechanism_scan_20261016/REPORT.md)。

本批依据前两批选择第23/24层attention与MLP四处计算，测全部非空组合的正向、逆向、恒等自替换和等距离随机对照，另重跑两条基线。总计 `15×4+2=62` 条；两条基线同时作为空组合结果。每个选定站点仅在prefill最后token介入一次。

三轮共412条生成，其中28条观察含4条基线重复，384条干预。它们围绕同一个主support案例，属于逐步探索；不是412条独立翻译样本。
