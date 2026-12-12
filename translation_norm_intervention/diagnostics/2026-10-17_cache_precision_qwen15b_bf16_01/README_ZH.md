# 1.5B 在 BF16 下的误差

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

最大误差为 0.421875，仍超过预设限制 0.25。换小模型没有消除两种算法之间的差异。

本次只用银行语境的 bank 例句。固定已经生成的前缀，比较复用缓存和从头计算的分数。

[方案](protocol.json) · [逐条记录](results.jsonl) · [结果](summary.json)

[返回排查记录](../README_ZH.md)
