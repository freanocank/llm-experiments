# 省内存的加载方法会改变分数吗？

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

1.5B 的三个例句各试三次。两种加载方法得到的 9 组记录和首个词元的全部分数逐项相同。7B 没做这组直接对照。

一组进程把权重全部转成 FP32，另一组只在计算时转换。两组都测原回答、第 7 层乘 0.5 和第 3 层乘 2。[附件索引](../../../.project/artifacts/local-artifacts.json)登记了两份本地分数数组。

[结果](summary.json) · [实验方案](frozen/protocol.json) · [常规加载](reference.jsonl) · [按需转换](streamed.jsonl)

[常规环境](reference-runtime.json) · [按需转换环境](streamed-runtime.json) · [常规日志](reference.log) · [按需转换日志](streamed.log)

[状态](status.json) · [文件清单](run-manifest.json)

[返回排查记录](../README_ZH.md)
