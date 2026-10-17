# support 机制追查：完整站点扫描

2026-10-16，基于[已完成首轮](../support_mechanism_20261016/REPORT.md)另行冻结。使用同一现有模型、同一对主prompt，检查更早的末尾计算，不增加训练或模型。

- [冻结设计](frozen/design.json)：74个新增站点，296项替换与2条基线重跑，合计298条。
- [运行状态](status.json)、[运行身份](runs/qwen7b_base_plain/records.run.json)。
- [原始结果](runs/qwen7b_base_plain/records.jsonl)：所有输出均保留。
- [独立验收](evidence/independent_verification.json)、[全部81站点表](analysis/all_sites.csv)、[分析](analysis/summary.json)。
- [研究报告](REPORT.md)：本批真实结果与解释。

已完成298/298条，独立程序验收3449/3449通过。核验初版的并列分数排序问题及修正保留于[说明](evidence/validation_erratum.md)。[联合替换与三轮汇总](../support_mechanism_joint_20261016/REPORT.md)给出后续真实结果。

第1–25层attention/MLP和第1–24层整体状态均执行正向、逆向、日常目标自替换和一个固定随机方向。加上首轮已有站点，形成81个站点的完整限定范围矩阵。该范围是在看到首轮结果后选择的探索性后续，不能当作独立样本确认。

两个基线先逐值核对首轮的完整首步读数、8 token以及86个捕获向量，再执行本批替换。全程只在prefill最后token介入一次。历史和首轮原始文件只读。
