# 半学习率GRPO随机种子复验

用户授权后固定两个新种子43、44，连同已有42做条件复验。详见 docs/17-GRPO随机种子复验-20260927.md。

有限队列按 plan.json 串行执行，每次短测通过并审计后重新加载同一原SFT起点正式训练。每次1003组，按最低验证MetricX固定四节点选点，全文200条COMET/BLEU/chrF后审计和画图。三种子结果全部保留。

当前CPU前检通过，GPU短测未运行；启动与进展以 events.jsonl、实际PID和训练日志为准。队列完成计算后仍需曲线视觉检查和Excel留档。不创建定时检测，不追加API/下载，不使用最终test/challenge。

## 已验证的启动事实

UTC 2026-09-27T04:07:16.186025+00:00：seed43已完成50组短测及独立审计，正式训练日志18/1003组；队列PID68968、训练PID70485经ps核实。seed44排队。此为有时间戳的观察，后续状态必须再查实际PID和增量。上一轮seed42主Excel留档已核验保存，收据在 reports/grpo-low-lr-archive-20260927/workbook-postcommit-check.json。
