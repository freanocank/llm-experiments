# 扩大 SFT 提高学习率组：完整训练曲线

来自 `runs/2026-09-23_sft_expanded_lr1e5_02` 的全部 6463 次更新及第 0／1000／2000／3000／4000／5000／6000／6463 步完整 200 条验证记录。末步验证 loss **1.26983654** 为预列七个训练后节点最低。loss 只是选点依据，译文质量见[独立评分](../sft-expanded-expanded_lr1e5-20260923/README_ZH.md)。

[训练曲线](training-progress.png)展示按监督 token 加权的 100 步窗口 loss、验证 loss、梯度、逐步耗时、单进程 Metal 占用与累计监督 token。`manifest.json`所列 15 份文件 SHA 已复核，图像目视检查通过；并发训练使耗时不能作为隔离速度或能耗比较。

此前同源的 `sft-expanded-lr1e5-progress-20260923-final` 快照保留，但其图下注误写为“阶段快照、尚无译文评分”；本版只修正图下注和快照范围标记，没有重训或改动原始训练记录。最终 test／challenge 未使用。
