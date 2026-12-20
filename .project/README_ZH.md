# 大模型行为与可解释性

[English](../README.md) | 中文 · [实验索引](docs/实验索引.md) · [数据和代码](docs/实验索引.md#数据和代码)

<!-- directory-readme: v1 -->

模型怎么选词、何时停笔、往哪走？下面六个问题各对应一组实验。想先核对一个结果，可以直接用[保存的输出重算首词元统计](#用保存的回答复算选词实验)，不用下载模型。

[`repetition-mechanism/`](../repetition-mechanism/README_ZH.md)<br>
**翻完一个词，为什么还在写？** Qwen2.5-7B-Instruct 收到普通文本时，6 次都写满 1,024 个词元。换成聊天格式，6 次都只答一个词。

[`term-sense-interp/`](../term-sense-interp/README_ZH.md)<br>
**不改提示，能让模型换个译词吗？** 同一句游戏台词，只替换模型作答前的一个向量，*support* 就从「支持」变成了「辅助」。

[`qwen-lora-translation/`](../qwen-lora-translation/README_ZH.md)<br>
**微调后的千问能超过 DeepSeek 吗？** 同一版千问在 300 条常规游戏文本上，三项得分都低于 DeepSeek 十轮均值。换成 100 条难例，三项都更高。

[`translation_norm_intervention/`](../translation_norm_intervention/README_ZH.md)<br>
**把一个向量乘以 2，译文会变吗？** 在 Qwen2.5-1.5B 的第 3 层放大目标词的向量，24 句中有 11 句译文变了。其中一句把「枣」变成了「苹果」。

[`nethack-agent-interp/`](../nethack-agent-interp/README_ZH.md)<br>
**NetHack 里，模型跟着什么走？** 在 24 间房里，改写同一条坐标规则，48 次比较中有 47 次换了方向。只换目标，有 5 次换向。

[`selector-bias/`](../selector-bias/README_ZH.md)<br>
**只挑原句，会怎样改变样本？** 一份 ChatGPT 记录中，入选消息有 20.35% 带问号。按季度和长度档匹配后，随机抽取的预期比例是 27.31%。

<details>
<summary>两个例子 · 换了方向就走对了吗？连续四次译得一样，下一次呢？</summary>

### 换了方向，还是没走对

在 [NetHack 的一间房](../nethack-agent-interp/README_ZH.md)里，两个目标分别在正北和正南。写「向东 x 增加」，让 Qwen3.5-4B 去哪个目标，它都选东。改写成「向西 x 减少」，两次都选西。两句话说的是同一条规则。四次选择全错了。后续实验还检查了角色走完两步时的位置。

### 连续四次译得一样，下一次呢？

*Sandals violate the restaurant’s dress code.* 只让 Qwen2.5-7B 翻译 *code*，前四次都答「规定」，「代码」每次排第二。换用六组新示例后，「代码」赢了两次，一次用游戏示例，一次用日常示例。

[选词实验](../term-sense-interp/README_ZH.md)里有 339 句在前四轮得到相同译文，开头的词元每次都单独排第一。我们按第一和第二名的平均分差从小到大排序。换用三组新游戏示例后，14 句换了首词元。只看分差最小的 85 句就能找到其中 **13 句**。

另有 5 句开头相同，后面变了。比如「种子」变成了「种子选手」。判断哪种译法合适，还要看原句。

</details>

## 用保存的回答复算选词实验

安装 Python 和 NumPy 后，在仓库根目录执行下方命令。脚本会先核对文件哈希，再用已保存的模型输出复算首词元变化的次数，无需下载模型权重。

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

## 许可范围

[MITNC-1.0 许可证](../LICENSE)仅适用于 freanocank 在本仓库中的原创源代码。数据集、提示词、模型输出、论文、图表等研究材料及第三方内容均不在本次授权范围内。

[封存的 NetHack 智能体](../nethack-agent-interp/frozen/LICENSE)沿用原有的 MIT 许可证。标有 [Apache 2.0 许可证](docs/Apache-2.0.txt)的 MetricX 和 Transformers 文件沿用上游条款及版权声明。
