# 读原句时看不到例题，译词还会变吗？

[七轮实验](../README_ZH.md) · [English overview](../README.md) · [上一轮](../support_mechanism_joint_20261016/README.md) · [下一轮](../support_sentence_mediation_20261016/README.md)

2026 年 10 月 16 日 · Qwen2.5-7B Base · *support* 第 4 轮，共 7 轮

同一句 *Their support roamed mid and set up two kills.*，Qwen2.5-7B Base 看完八组日常示例后答「支持」。把第 5、6 组从 *kitchen*、*library* 换成 *heal*、*cooldown*，模型就答「辅助」。两份输入都是 177 个词元。

**让模型在读这句话时看不到前面的例题，它又答了「支持」。** 此时模型在准备回答的位置仍可以读到那些例题。我们只在读入提示时限制指定位置之间的注意力，生成阶段恢复正常。[路径对照](analysis/path_effects.csv)和[正常输入的回答](analysis/behavior.csv)可以并排看。

在三个完全隔离的对照中，28 层的指定区域和第一步分数逐值相同。只遮掉部分连接时，信息仍可能经由其他例题传过来。[四轮报告](../support_natural_cue_20261016/REPORT.md)解释了这一点。[词义初评](evidence/sense_review.json)由看不到实验条件的智能体完成。

这次运行没有中断。原程序先保存对照记录再检查，恢复运行时会跳过已保存的行。独立检查重新核对了本批的全部对照。

**In English**  Blocking the sentence’s access to earlier examples changed 辅助 back to 支持, even though the answer position could still attend to those examples.

## 核对这 245 条记录

[实验方案](frozen/design.json) · [实验输入](https://raw.githubusercontent.com/freanocank/llm-experiments/refs/heads/main/term-sense-interp/results/support_input_paths_20261016/frozen/records.jsonl)（[文件页](frozen/records.jsonl)） · [运行代码](code/) · [原始回答](https://raw.githubusercontent.com/freanocank/llm-experiments/refs/heads/main/term-sense-interp/results/support_input_paths_20261016/runs/qwen7b_base_plain/records.jsonl)（[文件页](runs/qwen7b_base_plain/records.jsonl)） · [结果汇总](analysis/summary.json)

[运行配置](runs/qwen7b_base_plain/records.run.json)和[运行状态](status.json)记录了这次生成的条件。[程序复核记录](evidence/independent_verification.json)显示，3,480 项检查全部通过。
