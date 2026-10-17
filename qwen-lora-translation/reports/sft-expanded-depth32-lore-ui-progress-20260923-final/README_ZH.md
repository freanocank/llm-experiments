# 扩充真实语料 SFT：6928步完整训练曲线

此目录封存 `runs/2026-09-23_sft_expanded_depth32_lore_ui_01` 的全部6928步训练日志、8个完整200条验证文件和配置；`training-progress.png`／`.svg`绘制训练 loss、验证 loss、梯度、耗时、Metal 内存和累计监督 token。实际训练使用 **193092** 个监督 token，终点验证 loss 为 **1.22488362**。

`manifest.json`所列15份文件 SHA 已逐项核验，图像已目视检查。曲线只显示训练过程，不代表译文质量；完整译文与 COMET／BLEU／chrF 见[正式评分](../sft-expanded-expanded_depth32_lore_ui-20260923/README_ZH.md)。
