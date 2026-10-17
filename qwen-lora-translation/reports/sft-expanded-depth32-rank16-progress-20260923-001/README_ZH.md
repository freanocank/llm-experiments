# 全 32 层 rank 16 LoRA：首个阶段训练曲线

`runs/2026-09-23_sft_expanded_depth32_rank16_02`已经连续完成 **1124／6463** 次更新。完整200条、7236个参考译文token验证的第1000步loss为 **1.30107508**；同数据、同层数rank8在该节点为 **1.31350385**。这只是当前节点的参考译文预测损失，不是COMET／BLEU质量评分。

[阶段曲线](training-progress.png)记录训练与验证loss、梯度、耗时、单进程Metal内存和监督token。`manifest.json`所列9份文件SHA均已复核，两份验证原件与run逐字节相同，图像已目视检查。当前运行PID和日志需在每次报告前重新核实；最终200条译文与自动评分尚未完成。DeepSeek十轮API复测同时运行，但它不占本组GPU训练槽位。最终test／challenge未使用。
