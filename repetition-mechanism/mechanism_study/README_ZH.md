# 写完「制作」之后，模型为什么还要往下写？

[English](README.md) | 中文 · [重复生成](../README_ZH.md) / `mechanism_study/`

<!-- directory-readme: v1 -->

[行为实验](../behavioral_baseline/README_ZH.md)收集了 24 条回答。我们挑了两个时刻做干预。**模型刚写完「制作」时，替换一个位置的内部状态就能让它停下。** 等它开始重复后，再屏蔽前面重复过的文字，4 个例子都打断了原来的循环，随后又出现了新的重复。

- **译词刚写完**　[`analysis/`](analysis/README_ZH.md) 比较停止概率与实际续写，[`runs/`](runs/README_ZH.md) 和 [`figures/`](figures/README_ZH.md) 给出逐次记录与图。
- **循环已经开始**　[`neuron_pilot/`](neuron_pilot/README_ZH.md) 测试抑制神经元，[`attention_history/`](attention_history/README.md) 测试屏蔽先前的重复片段。
- **复核方法**　[`docs/`](docs/README_ZH.md) 和 [`references/`](references/README_ZH.md) 说明设计依据。程序、运行前快照和检查工具分别在 [`code/`](code/README_ZH.md)、[`frozen/`](frozen/) 和 [`support/`](support/README_ZH.md)。

## 第一步，停在译词末尾

先让两种输入都写到「制作」或「支持」，再看模型预测的下一个词元。接着试试把聊天时的内部状态换给普通文本，反过来也试一次。每次只换译词末尾那一个位置，分别在第 7、14、21、25 个计算块之后做替换。

给指令版八个示例，让它翻译 *craft*，在第 25 个计算块之后交换状态，结果如下。

| 接收状态的输入 | 换入哪种状态 | 下一步结束的概率 | 实际续写 |
|---|---|---|---|
| 普通文本 | 聊天格式 | 0.0871% → 99.2854% | 立即结束 |
| 聊天格式 | 普通文本 | 99.9987% → 0.0070% | 另起两行写「或」和「手工制作」才停 |

反过来换，聊天回答只是多写了两行，随后仍然停了。换成 *support*，普通文本即使接收了聊天状态，也没有立刻停下。

[首轮报告](REPORT.md)给出其他位置和对照，[逐次替换表](analysis/patch_results.csv)保留了 288 次测试，包括 48 次自身替换和 144 次随机对照。看[两种译词的逐项比较](analysis/README_ZH.md)，可以查到效果没有出现的条件。

## 第二步，循环已经开始了

| 怎么试 | 实际观察 | 继续看 |
|---|---|---|
| 在七个短循环里改变可见的重复次数 | 从重复一遍增加到两遍，七个案例中有五个的下一轮平均词元概率反而下降 | [历史长度与逐次概率](analysis/README_ZH.md) |
| 暂时抑制前馈网络里选出的部分神经元 | 六次中只有一次改变了原文，六次都没有停。部分随机对照的改动幅度和预期不符 | [神经元实验与精度复查](neuron_pilot/README_ZH.md) |
| 在所有层阻止模型回看之前的重复片段 | 四个案例都很快偏离旧循环，随后又开始新的重复 | [逐层屏蔽的结果](attention_history/runs/README_ZH.md) · [本批目录](attention_history/README.md) · [报告](attention_history/REPORT.md) · [只屏蔽部分注意力头](attention_history/head_followup/README_ZH.md) |

## 怎样复核首轮实验

- 从[事先写下的方案](PLAN.md)和[方法说明](docs/README_ZH.md)开始。查[参考笔记](references/README_ZH.md)、[原始回答核查](behavior_audit.jsonl)和[来源清单](source_manifest.json)可了解样本如何选出。
- [运行前保存的文件](frozen/)保留当时用的版本。[代码说明](code/README_ZH.md)解释程序分工。整理目录时调整过 `code/common.py` 的读取路径。
- 从[逐次运行](runs/README_ZH.md)查到[分析表](analysis/README_ZH.md)和[图](figures/README_ZH.md)。[辅助检查](support/README_ZH.md)、[校验记录](validation.json)、[交付清单](delivery_manifest.json)和[完成记录](COMPLETION.json)描述首轮。两项后续实验各有独立记录。
