# 真实语料扩充组：首个验证节点

`runs/2026-09-23_sft_expanded_depth32_lore_ui_01` 已实际训练超过 1000 步，首个预定节点完整覆盖同一 200 条开发验证、7236 个参考译文 token；验证 loss **1.31681836**。原全32层rank8控制组在第1000步为 **1.31350385**。这只是训练中的损失对照，尚无本组200条生成译文、COMET或BLEU，不能判断最终翻译质量。

`train_steps_snapshot.jsonl`保留截至1025步的逐步loss、正梯度、耗时和内存，`valid_step_1000.json`保留逐条验证结果，`training-progress.png`／`.svg`绘出当时曲线。`manifest.json`记录9份文件SHA；来源验证文件逐字节一致、哈希与图像均核验。当前是**阶段快照**，训练仍须按冻结协议达到6928步并在七个预定节点选最低完整验证loss。最终test／challenge未使用。
