# 1.5B 在 BF16 下的误差

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

即使换成小模型，最大误差仍达到 0.421875，超过预设的 0.25。

我们用同一句话里的 *bank* 再试了一遍。把已经生成的文字固定下来，复用缓存和从头计算仍然会得到不同的分数。

[方案](protocol.json) · [逐条记录](results.jsonl) · [结果](summary.json)

[返回排查记录](../README_ZH.md)
