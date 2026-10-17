# support 自然输入中的语境词状态：200项

2026-10-16，200/200生成完成，2857/2857项独立程序验收通过。

- [四轮续研报告](REPORT.md)：本次继续研究的综合解释。
- [设计](frozen/design.json)、[输入](frozen/records.jsonl)、[原始记录](runs/qwen7b_base_plain/records.jsonl)。
- [运行身份](runs/qwen7b_base_plain/records.run.json)、[状态](status.json)、[验收](evidence/independent_verification.json)。
- [全部28层](analysis/natural_cue_layers.csv)、[分析](analysis/summary.json)。

接收输入保持自然A/B，仅将roamed/mid/kills对应四个位置的block输出交换；roamed分为两个token。每层包含正向、反向、B恒等自替换，以及作用于B的四个等Frobenius随机方向。正向均未把A改为辅助；反向在第6–17、19层把自然B的辅助改为支持。112个随机方向中111个为辅助，一个为支持。

这些是固定案例与固定方向的描述性结果，不估计模型普遍修复率或随机扰动总体概率。前序：[245项路径](../support_input_paths_20261016/README.md)、[191项中介](../support_sentence_mediation_20261016/README.md)、[219项词组细分](../support_cue_mediation_20261016/README.md)。
