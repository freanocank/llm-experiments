# 撤回的 v4 方案怎样处理超长译文？

[English](README.md) | 中文

<!-- directory-readme: v1 -->

2026 年 9 月 22 日。v4 曾考虑给 COMET 无法完整评分的候选总奖励 −1。译文太长只能说明评分器容量不够，不能据此认定翻译质量很差。这个处理方式随后被撤回。

C、D 各短测了 21 组，没有候选触发这项惩罚。正式 v4 训练没有启动。[结果文件](result.json)记录停止，[事件记录](events.jsonl)保留执行顺序。后续改为先保存候选再评分，另做[完整输入核查](../metricx-preflight-20260922/README_ZH.md)。[原始容量分析](../../docs/12-COMET长度限制与停止记录.md)

## 相关文件

[failure.txt](failure.txt) · [plan.json](plan.json) · [power-control.json](power-control.json) · [state.json](state.json)

[返回报告索引](../README_ZH.md)
