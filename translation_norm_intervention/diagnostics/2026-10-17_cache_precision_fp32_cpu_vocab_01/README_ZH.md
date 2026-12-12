# 把词表计算移到 CPU

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

进程在设备间复制数据时等待，随后被终止。保留的结果文件没有评分记录，无法判断精度。

本次只用银行语境的 bank 例句。固定已经生成的前缀，比较复用缓存和从头计算的分数。

[方案](protocol.json) · [逐条记录](results.jsonl) · [停止原因](failure.json)

[返回排查记录](../README_ZH.md)
