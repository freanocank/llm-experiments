# 扩大SFT学习率减半组启动记录

[English](README.md) | 中文

扩大续训的200条COMET与BLEU均低于DeepSeek，因此按提前冻结的单变量协议，从基座训练学习率减半组并重建优化器。已由PID和递增的梯度步日志验证启动，结果仍待完成。

- plan.json（仅本地）
- [state.json](state.json)
- `train.log`（本地训练日志）
