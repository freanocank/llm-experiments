# 模型怎样判断游戏术语该译成哪个意思？

[English](README.md) | 中文 · [仓库首页](../.project/README_ZH.md) · `term-sense-interp/`

<!-- directory-readme: v1 -->

*Their support roamed mid and set up two kills.* 这里的 *support* 指队伍里的辅助。Qwen2.5-7B 基础版却答了「支持」。哪些信息能让它选对词？

**换掉提示里的四个例子，模型改答「辅助」。** 保持提示不变，只替换模型即将作答时的一个向量，也能让它改口。把替换位置移到写着 *support* 的那一行，它仍答「支持」。

## 项目目录

- **读懂一个例子**　[`docs/`](docs/README_ZH.md) 从提示讲到译词，[`results/`](results/README_ZH.md) 按问题列出原始回答、替换实验和新词测试。
- **查词表和评阅记录**　[`data/`](data/README_ZH.md) 收录早期词表与提示，后续输入跟各批结果放在一起。[`outputs/`](outputs/README_ZH.md) 说明人工核对了什么。
- **查计算方法**　[`scripts/`](scripts/README_ZH.md) 包含生成与评分程序，[`tests/`](tests/README_ZH.md) 列出检查方法。部分程序会加载模型。

## 从哪一个例子读起？

| 想知道什么 | 从哪里看 | 阅读时留意什么 |
|---|---|---|
| 候选分数低，也可能译对吗？ | [五种模型与提示组合的复验](results/replication_20260918/FINAL_REPORT.md) | *craft* 的分数只比较「合成」和「手艺」，真正生成的可能是第三个词「制作」。 |
| 句子里的哪些词会影响 *support*？ | [替换位置的对照](results/position_controls_20260918/FINAL_REPORT.md) · [语境词实验](results/support_natural_cue_20261016/REPORT.md) | 另一组实验同时替换 *roamed*、*mid* 和 *kills* 三处的内部状态，能让「辅助」变回「支持」。反向替换没能让它答出「辅助」。 |
| 加入游戏示例后，模型更能区分语境吗？ | [30 个名词的成对语境](results/paired_senses_20261212/README_ZH.md) | 给出游戏示例后，两种模型在一对句子里都命中对应词表的次数增加了。词表也可能漏掉合适的同义词。 |
| 连续四次回答相同，换一组示例还会变吗？ | [96 个新词的实验](results/runner_up_20261212/README_ZH.md) · [逐句数据](results/runner_up_20261212/outcomes.csv) | Qwen2.5-7B 最初表现稳定的 339 句中，换用三组新游戏示例后，有 14 句的首个译文词元改变。优先复查分差最小的 85 句能找到其中 13 句。 |

**两次实验比的分数有什么不同？** 早期实验由研究者指定两个译法，比较它们的开头。96 词实验看的是模型生成首个译文词元时，整个词表里第一名和第二名相差多少分。开头变了，可能只是换了个同义词，也可能连意思都变了。要分清这两种情况，得把完整回答放回原句。

[已发布文章《保持 Prompt 不变，替换模型的中间计算结果能改变译词吗？》](https://mp.weixin.qq.com/s/AVt4BvhKmAWiXCQspMEFkA) · [60 个新词的预警检验与 monitor 案例](results/alert_transfer_20261212/README_ZH.md)

[`HANDOFF.md`](HANDOFF.md) 记录方法调整、历史修订和人工审核进度。[`.gitignore`](.gitignore) 列出仅在本机保存的文件。
