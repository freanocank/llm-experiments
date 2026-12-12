# 7B 在 MPS 上用 FP32 加载

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

加载模型时，进程以代码 139 退出。没有可比较的分数，日志无法确定原因。

本次只用银行语境的 bank 例句。固定已经生成的前缀，比较复用缓存和从头计算的分数。

[方案](protocol.json) · [停止原因](failure.json)

[返回排查记录](../README_ZH.md)
