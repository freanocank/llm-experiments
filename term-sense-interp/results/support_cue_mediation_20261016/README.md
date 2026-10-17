# support 语境词组细分：219项

2026-10-16，219/219生成完成，7115/7115项独立程序验收通过。

- [设计](frozen/design.json)、[输入](frozen/records.jsonl)、[原始记录](runs/qwen7b_base_plain/records.jsonl)。
- [运行身份](runs/qwen7b_base_plain/records.run.json)、[状态](status.json)、[验收](evidence/independent_verification.json)。
- [单层cue回放](analysis/one_shot.csv)、[四个自然词单位的全部组合](analysis/natural_word_replays.csv)、[分析](analysis/summary.json)。
- [综合研究报告](../support_natural_cue_20261016/REPORT.md)。

在B的示例→句子屏蔽背景下，28个单层回放均未输出辅助；第11–14层出现支援，其他为支持。持续回放roamed、mid、kills三词位置可输出辅助(+.500)，加入two为+.625。15个非空词组组合中，仅这两种输出辅助。自然A、匹配A方向、随机方向在15个组合中均为支持。

这不证明必须持续28层，少数层或窗口未在本批测试。自然词位置的状态也不等于已解码的语义特征。后续使用未屏蔽自然输入检验[局部反向交换](../support_natural_cue_20261016/README.md)。
