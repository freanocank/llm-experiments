# 模型怎样判断游戏术语该译成哪个意思？

[English](README.md) | 中文 · [仓库首页](../.project/README_ZH.md)

<!-- directory-readme: v1 -->

> Their **support** roamed mid and set up two kills.

只让 Qwen2.5-7B 基础模型翻译句中的 *support*。用一组示例时，它答「支持」。换一组示例，原句不动，它答「辅助」。如果连示例都保持不变，只替换模型计算过程中的一部分数值，有时也能改变译词。

## 选一个问题看

| 想知道什么 | 从哪里看 | 阅读时留意什么 |
|---|---|---|
| 候选分数低，也可能译对吗？ | [五种模型与提示组合的复验](results/replication_20260918/FINAL_REPORT.md) | *craft* 的分数只比较「合成」和「手艺」，真正生成的可能是第三个词「制作」。 |
| 句子里的哪些词会影响 *support*？ | [替换位置的对照](results/position_controls_20260918/FINAL_REPORT.md) · [语境词实验](results/support_natural_cue_20261016/REPORT.md) | 在单列术语的末尾替换，与在准备回答的位置替换，结果不同。单句结果还不能说明模型把游戏知识存在哪里。 |
| 加入游戏示例后，模型更能区分语境吗？ | [30 个名词的成对语境](results/paired_senses_20261212/README_ZH.md) | 同一个词放进两句话，看看两句是否各自命中相应词表。词表可能漏掉同义表达，译文质量仍需人工判断。 |
| 连续四次回答相同，换一组示例还会变吗？ | [96 个新词的实验](results/runner_up_20261212/README_ZH.md) · [逐句数据](results/runner_up_20261212/outcomes.csv) | Qwen2.5-7B 最初表现稳定的 339 句中，换用三组新游戏示例后，有 14 句的首个译文词元改变。优先复查分差最小的 85 句能找到其中 13 句。 |

**先分清两种分差。** 早期实验比较研究者指定的两个译法。96 词实验则看模型生成第一个译文词元时，整个词表里第一名和第二名的分差。这个词元改变说明输出有变化，译得好不好还要把完整回答放回原句判断。

[已发布文章《保持 Prompt 不变，替换模型的中间计算结果能改变译词吗？》](https://mp.weixin.qq.com/s/AVt4BvhKmAWiXCQspMEFkA) · [60 个新词的预警检验与 monitor 案例](results/alert_transfer_20261212/README_ZH.md)

## 查原始证据

按问题找报告和逐条回答，打开[实验结果](results/README_ZH.md)。想先走一遍完整例子，打开[阅读指南](docs/README_ZH.md)。[研究记录](HANDOFF.md)保留了方法调整、历史修订和人工审核进度。

[数据](data/README_ZH.md)收录早期词表和提示，后续实验的输入随各批结果保存。[脚本](scripts/README_ZH.md)和[测试](tests/README_ZH.md)中有些会加载模型。[评阅材料](outputs/README_ZH.md)说明哪些文件只保留在本地，另见 [Git 忽略规则](.gitignore)。
