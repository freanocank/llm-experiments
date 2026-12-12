# 大语言模型实验 · 行为与可解释性

[English](../README.md) | 中文

<!-- directory-readme: v1 -->

[从公众号文章找实验](docs/实验索引.md) · [按文件名查资料](docs/file-catalog.md)

**什么会让语言模型改变答案？** 我们改写提示、干预模型内部的激活值，也比较微调前后的模型。有些实验记录模型给每个候选词打了多少分，另一些追踪它最终译出了什么、往哪走、能否完成任务。

## 从两个实验看起

### [NetHack · 智能体跟着目标走，还是跟着说明里的方向走？](../nethack-agent-interp/README_ZH.md)

一间房里，两个目标分别在正北和正南。提示写「向东 x 增加」时，无论要求去哪个目标，Qwen3.5-4B 都往东走。换成「向西 x 减少」，它两次都往西走。这两句话描述的是同一套坐标规则。

在 24 间房的配对实验中，只改写坐标说明，模型有 **47/48** 次换了方向。只切换目标，模型有 **5/48** 次换了方向。后续实验还检验了智能体能否在两步内真正到达目标。

### [翻译 · 连续四次译得一样，第一名领先多少？](../term-sense-interp/README_ZH.md)

*Sandals violate the restaurant’s dress code.* 只让 Qwen2.5-7B 翻译句中的 *code*，前四次它都答「规定」，「代码」每次都排第二。换用六组新示例后，「代码」有两次反超。

有 339 句在前四组示例下的译文都一致。我们看模型生成译文的第一个词元时，第一名比第二名高出多少分，再按四次的平均分差从小到大排序。换用三组新游戏示例后，有 14 句的首词元发生变化。只复查分差最小的 85 句，就能找到其中 **13 句**。这项实验衡量输出稳定性，未评价译文质量。

## 研究方向

| 研究 | 改变什么 | 测量什么 |
|---|---|---|
| [智能体决策](../nethack-agent-interp/README_ZH.md) | 目标、地图、坐标措辞和内部激活值 | 方向分数、第一步和实际到达情况 |
| [语境与选词](../term-sense-interp/README_ZH.md) | 句子语境与提示示例 | 首个译文词元的分数和完整译文 |
| [重复生成](../repetition-mechanism/README_ZH.md) | 提示结构、注意力和前馈网络激活值 | 重复的词元序列和停止生成的时机 |
| [残差流干预](../translation_norm_intervention/README_ZH.md) | 指定层、指定词元位置的向量模长或方向 | 候选分数、生成文本和后续层的激活值 |
| [微调与泛化](../qwen-lora-translation/README_ZH.md) | LoRA 训练数据与训练目标 | 在不同测试集上的翻译得分 |

## 复算一个结果

安装 Python 和 NumPy 后，在仓库根目录执行下方命令。脚本会先核对文件哈希，再用已保存的模型输出复算上面的翻译实验，无需下载模型权重。

```sh
python3 -B term-sense-interp/results/runner_up_20261212/reproduce.py
```

[实验索引](docs/实验索引.md) · [公开范围与脱敏说明](docs/公开范围.md) · [本地保留的附件](artifacts/README.md)

<details>
<summary>检查仓库完整性</summary>

需要 Git 和 Python 3.10 或更新版本。以下命令检查文件完整性、Python 语法和导航链接，不运行模型推理。

```sh
python3 -B -m unittest discover -s .project/tests -v
python3 -B .project/scripts/check_repo.py
```

</details>
