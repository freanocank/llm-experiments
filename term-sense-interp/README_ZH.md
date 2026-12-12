# 模型怎样判断游戏术语该译成哪个意思？

[English](README.md) | 中文 · [仓库首页](../.project/README_ZH.md)

<!-- directory-readme: v1 -->

> Their **support** roamed mid and set up two kills.

这句话里的 *support* 指队伍里的辅助。让 Qwen2.5-7B 基础模型只翻译这一个词，它先答「支持」。换掉提示里的几条例句，原句保持不变，它改答「辅助」。另一次，我们把整段提示原样保留，只替换了模型准备回答时的一组数值。它也从「支持」改答「辅助」。

## 从哪一个例子读起？

| 想知道什么 | 从哪里看 | 阅读时留意什么 |
|---|---|---|
| 候选分数低，也可能译对吗？ | [五种模型与提示组合的复验](results/replication_20260918/FINAL_REPORT.md) | *craft* 的分数只比较「合成」和「手艺」，真正生成的可能是第三个词「制作」。 |
| 句子里的哪些词会影响 *support*？ | [替换位置的对照](results/position_controls_20260918/FINAL_REPORT.md) · [语境词实验](results/support_natural_cue_20261016/REPORT.md) | 同一句话，换掉术语行末尾的状态，模型仍答「支持」。换掉准备回答时的状态，有时会改答「辅助」。 |
| 加入游戏示例后，模型更能区分语境吗？ | [30 个名词的成对语境](results/paired_senses_20261212/README_ZH.md) | 把同一个词放进两句话，检查译法是否随语境变化。遇到词表外的表达，再读原句判断它是不是合适的同义词。 |
| 连续四次回答相同，换一组示例还会变吗？ | [96 个新词的实验](results/runner_up_20261212/README_ZH.md) · [逐句数据](results/runner_up_20261212/outcomes.csv) | Qwen2.5-7B 最初表现稳定的 339 句中，换用三组新游戏示例后，有 14 句的首个译文词元改变。优先复查分差最小的 85 句能找到其中 13 句。 |

**两次实验比的分数有什么不同？** 早期实验由研究者指定两个译法，比较它们的开头。96 词实验看的是模型生成首个译文词元时，整个词表里第一名和第二名相差多少分。开头变了，可能只是换了个同义词，也可能连意思都变了。要分清这两种情况，得把完整回答放回原句。

[已发布文章《保持 Prompt 不变，替换模型的中间计算结果能改变译词吗？》](https://mp.weixin.qq.com/s/AVt4BvhKmAWiXCQspMEFkA) · [60 个新词的预警检验与 monitor 案例](results/alert_transfer_20261212/README_ZH.md)

## 查原始证据

[实验结果](results/README_ZH.md)按问题整理了报告和逐条回答。[阅读指南](docs/README_ZH.md)用一个完整例子演示怎样核对分数。[研究记录](HANDOFF.md)保留了方法调整、历史修订和人工审核进度。

[数据](data/README_ZH.md)收录早期词表和提示，后续实验的输入随各批结果保存。[脚本](scripts/README_ZH.md)和[测试](tests/README_ZH.md)中有些会加载模型。[评阅材料](outputs/README_ZH.md)说明哪些文件只保留在本地，另见 [Git 忽略规则](.gitignore)。
