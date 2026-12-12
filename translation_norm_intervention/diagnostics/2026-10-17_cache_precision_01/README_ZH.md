# 7B 降低精度时，缓存和重算相差多少？

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

BF16 的最大误差为 0.640625。FP16 出现了无法表示的数值（NaN）。两种设置都没有通过原定检查。

本次只用银行语境的 bank 例句。固定已经生成的前缀，比较复用缓存和从头计算的分数。

[方案](protocol.json) · [逐条记录](results.jsonl) · [结果](summary.json)

[返回排查记录](../README_ZH.md)
