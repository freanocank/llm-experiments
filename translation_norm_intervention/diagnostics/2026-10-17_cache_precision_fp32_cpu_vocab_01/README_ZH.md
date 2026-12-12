# 把词表计算移到 CPU

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

进程在设备间传输数据时一直等待，实验在评分前中止。

这次尝试让 CPU 负责计算词表分数。下方的结果文件在程序启动时就已建立，里面没有评分记录。

[方案](protocol.json) · [逐条记录](results.jsonl) · [停止原因](failure.json)

[返回排查记录](../README_ZH.md)
