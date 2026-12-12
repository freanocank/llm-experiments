# 换用 MetricX 后，三组训练完成了吗？

[English](README.md) | 中文

<!-- directory-readme: v1 -->

**C、D、F 三组均已完成训练。** [队列结束记录](result.json)里的 `analysis_status: PENDING` 表示训练结束时分析还没完成。后来单独完成了下面三份评测，都是同一批 200 条开发题。

| 训练方法 | 选中第几组 | COMET | BLEU | chrF |
|---|---:|---:|---:|---:|
| [C · 先学原译，再做 GRPO](../metricx-grpo-c-20260923/README_ZH.md) | 500 | 0.83159 | 43.13 | 52.76 |
| [D · 在 C 的设计上加多样性奖励](../metricx-grpo-d-20260923/README_ZH.md) | 1,003 | 0.83365 | 43.76 | 53.83 |
| [F · 从原版直接做 GRPO](../metricx-grpo-f-20260923/README_ZH.md) | 1,003 | 0.83053 | 42.62 | 53.25 |

每组先短测，随后从各自规定的起点重新开始。C 和 D 用同一个监督微调版，彼此独立。每次训练处理 1,003 条原文，每条生成四个候选。按验证集平均 MetricX 最低的规则选模型，再报表中三项分数。选模型用过这些题，因此这里只描述开发结果。[后续测试](../README_ZH.md)另报。

## 相关文件

[events.jsonl](events.jsonl) · [plan.json](plan.json) · [run_metricx_queue.py](run_metricx_queue.py) · [state.json](state.json)

[返回报告索引](../README_ZH.md)
