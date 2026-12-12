# 7B 降低精度时，缓存和重算相差多少？

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

BF16 的最大误差为 0.640625。FP16 则算出了无效值（NaN）。两者都没通过原定的精度检查。

同一个银行例句，分别用 BF16 和 FP16 计算。我们把已经生成的文字固定下来，比较模型复用缓存和从头计算时给下一个词元打的分。

[方案](protocol.json) · [逐条记录](results.jsonl) · [结果](summary.json)

[返回排查记录](../README_ZH.md)
