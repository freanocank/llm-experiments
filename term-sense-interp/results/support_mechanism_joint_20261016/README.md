# 单独换一处没用，同时换几处呢？

[七轮实验](../README_ZH.md) · [English overview](../README.md) · [上一轮](../support_mechanism_scan_20261016/README.md) · [下一轮](../support_input_paths_20261016/README.md)

2026 年 10 月 16 日 · Qwen2.5-7B Base · *support* 第 3 轮，共 7 轮

我们从[首轮](../support_mechanism_20261016/REPORT.md)和[逐层对照](../support_mechanism_scan_20261016/REPORT.md)里挑出四处计算，分别是第 23、24 层的注意力模块和前馈网络。Qwen2.5-7B Base 在日常示例下把 *support* 译成「支持」。读到提示末尾时，我们把这四处计算中的一部分换成模型看过游戏示例时的结果。

**只换一处或两处，答案都还是「支持」。换三处有两种组合改答「辅助」，四处全换也改了。** [16 种组合](analysis/all_combinations.csv)包括什么也不换的情况。其余 15 种各做正向、反向、自身替换和一次等距离随机替换，再加上两条未改动的回答，共 62 条。

[三轮报告](REPORT.md)和[结果图](analysis/support_mechanism_overview.png)汇总了 412 条生成记录。其中 28 条是观察，含 4 次重复测量，另有 384 次干预。三轮都围绕同一句话。[可编辑的图](analysis/support_mechanism_overview.svg)保留了每组的候选分差。

**In English**  No single swap or pair of swaps changed the translation. Two of the four triples did, as did the full set. The three studies together cover 412 responses to one case.

## 核对这 62 条记录

[实验方案](frozen/design.json) · [实验输入](frozen/patches.jsonl) · [运行代码](code/) · [原始回答（JSONL）](runs/qwen7b_base_plain/records.jsonl) · [结果汇总](analysis/summary.json)

[运行配置](runs/qwen7b_base_plain/records.run.json)和[运行状态](status.json)记录了这次生成的条件。[程序复核记录](evidence/independent_verification.json)显示，793 项检查全部通过。
