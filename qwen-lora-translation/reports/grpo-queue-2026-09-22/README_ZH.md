# 早期 GRPO 为什么没有跑完？

[English](README.md) | 中文

<!-- directory-readme: v1 -->

2026 年 9 月 22 日。[最后一次事件](events.jsonl)记录了 C 组 `2026-09-22_grpo_c_02` 以退出码 1 停止。[结果](result.json)中的 `manifest running` 是报错时清单里的状态。这次运行已经结束，不能把它当作仍在训练的任务。

当时的[计划](plan.json)允许同时运行两个 GPU 任务，先短测，再进行 C、D、F 正式训练。这里保留报错和早期尝试。[数值检查](../../docs/11-GRPO执行与数值记录.md)和[评分长度](../../docs/12-COMET长度限制与停止记录.md)分别解释遇到的两种问题。后来完成的三组实验另见 [MetricX 训练记录](../metricx-queue-20260922/README_ZH.md)。

## 相关文件

[failure.txt](failure.txt) · [power-control.json](power-control.json) · [state.json](state.json)

[返回报告索引](../README_ZH.md)
