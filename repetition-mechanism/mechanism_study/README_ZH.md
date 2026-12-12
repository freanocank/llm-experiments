# 写完「制作」之后，模型为什么还要往下写？

[English](README.md) | 中文

<!-- directory-readme: v1 -->

[行为实验](../behavioral_baseline/README_ZH.md)保存了两道翻译题的 24 条回答。这里沿用这批输入和输出，分别追问两个问题。模型刚写完译词时，能不能让它改选结束标记？等它已经开始重复，能不能打断原来的循环？后来复验系统提示得到的 16 条回答没有参加这批干预。

## 第一步，停在译词末尾

把译词固定为「制作」或「支持」，再看下一个词元。为了区分相关性和因果作用，研究者先读出各层的预测，再把一个输入条件下的内部状态换到另一个条件中。每次只换最后一个位置，分别试了第 7、14、21、25 个计算块之后的状态。

在指令版、*craft*、八个示例的条件下，第 25 个计算块之后的替换产生了双向变化。

| 接收状态的输入 | 换入哪种状态 | 下一步结束的概率 | 实际续写 |
|---|---|---|---|
| 普通文本 | 聊天格式 | 0.0871% → 99.2854% | 立即结束 |
| 聊天格式 | 普通文本 | 99.9987% → 0.0070% | 另起两行写「或」和「手工制作」才停 |

这是一个具体位置上的结果。*support* 没有出现相同的双向变化。立即停下、稍后停下、陷入重复，三者要分开看。[首轮报告](REPORT.md)给出其他位置和对照，[逐次替换表](analysis/patch_results.csv)保留了 288 次测试，包括 48 次自身替换和 144 次随机对照。看[两种译词的逐项比较](analysis/README_ZH.md)，可以查到效果没有出现的条件。

## 第二步，循环已经开始了

| 怎么试 | 实际观察 | 继续看 |
|---|---|---|
| 在七个短循环里改变可见的重复次数 | 五个案例中，下一轮各词元的平均概率至少有一次随重复次数增加而下降 | [历史长度与逐次概率](analysis/README_ZH.md) |
| 暂时抑制前馈网络里选出的部分神经元 | 六个候选干预条件里，一次偏离旧循环，零次生成结束标记。部分随机对照的强度失配 | [神经元实验与精度复查](neuron_pilot/README_ZH.md) |
| 在所有层阻止模型回看之前的重复片段 | 四个案例都很快偏离旧循环，随后又开始新的重复 | [逐层屏蔽的结果](attention_history/runs/README_ZH.md) · [本批目录](attention_history/README.md) · [报告](attention_history/REPORT.md) · [只屏蔽部分注意力头](attention_history/head_followup/README_ZH.md) |

## 怎样复核首轮实验

- 从[事先写下的方案](PLAN.md)和[方法说明](docs/README_ZH.md)开始。查[参考笔记](references/README_ZH.md)、[原始回答核查](behavior_audit.jsonl)和[来源清单](source_manifest.json)可了解样本如何选出。
- [运行前保存的文件](frozen/)保留当时用的版本。[代码说明](code/README_ZH.md)解释程序分工。整理目录时调整过 `code/common.py` 的读取路径。
- 从[逐次运行](runs/README_ZH.md)查到[分析表](analysis/README_ZH.md)和[图](figures/README_ZH.md)。[辅助检查](support/README_ZH.md)、[校验记录](validation.json)、[交付清单](delivery_manifest.json)和[完成记录](COMPLETION.json)描述首轮。两项后续实验各有独立记录。

[返回上一级](../README_ZH.md)
