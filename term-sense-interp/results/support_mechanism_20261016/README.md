# 换一道例题，*support* 会从「支持」变成「辅助」吗？

[七轮实验](../README_ZH.md) · [English overview](../README.md) · [下一轮](../support_mechanism_scan_20261016/README.md)

2026 年 10 月 16 日 · Qwen2.5-7B Base · *support* 第 1 轮，共 7 轮

*Their support roamed mid and set up two kills.* 这句话里的 *support* 指队伍里的辅助。给 Qwen2.5-7B Base 看八组日常翻译示例，它却答「支持」。

我们保持这句话不变，只换最后四组示例中的一组。**换成 *cooldown*、*mana* 或 *armor* 的例题，模型都会改答「辅助」。只换成 *heal* 的例题，它仍答「支持」。** 每次换掉的是整组例句和译文。[16 种组合](analysis/factorial.csv)列出了全部首行回答。

再把例题换回去，单独替换模型最后三层中某个注意力模块或前馈网络的输出，六次都没能让模型答出「辅助」。换入第 25 层的整个状态却成功了。[下一轮](../support_mechanism_scan_20261016/README.md)把范围扩大到更早的层。

[首轮报告](REPORT.md)区分了 24 条观察和 28 次替换。每次保留前 8 个词元，比较的是第一个译词。模型权重按本地文件路径、大小和修改时间登记，配置、分词器、代码、输入及保存的向量另有哈希值。此次没有中断。若从中断处继续，原程序会跳过已有的测量文件。独立检查重新读取了本次测量，误差为零。

**In English**  With the sentence fixed, three of the four individual example swaps changed 支持 (*help*) to 辅助 (*support player*). Each swap replaced a whole example, including its translation.

## 核对这 52 条记录

[实验方案](frozen/design.json) · [实验输入](frozen/observations.jsonl) · [运行代码](code/) · [原始回答（JSONL）](runs/qwen7b_base_plain/records.jsonl) · [结果汇总](analysis/summary.json) · [各模块的分数](analysis/component_profiles.json)

[运行配置](runs/qwen7b_base_plain/records.run.json)和[运行状态](status.json)记录了这次生成的条件。[程序复核记录](evidence/independent_verification.json)显示，562 项检查全部通过。
