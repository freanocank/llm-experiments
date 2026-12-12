# 7B 全部改用 CPU 和 FP32

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

加载模型时中断，没有评分。记录当时可用内存为 8.77 GiB，交换空间已用 16.53 GiB。随后按原方案换用 1.5B。

本次只用银行语境的 bank 例句。固定已经生成的前缀，比较复用缓存和从头计算的分数。

[方案](protocol.json) · [停止原因](failure.json)

[返回排查记录](../README_ZH.md)
