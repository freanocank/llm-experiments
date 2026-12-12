# 第三次卡在预测接口

[English](README.md) | 中文

<!-- directory-readme: v1 -->

在 macOS 上，评分接口同时用了零个工作进程和 fork 设置，程序因此报错。下一次改用一个工作进程。

- [核对运行状态和文件清单](run-manifest.json)
- [输入与程序配置](inputs/)
- [原始运行日志](logs/)
- [中断或报错位置](logs/failure.txt)

[返回上一级](../README_ZH.md)
