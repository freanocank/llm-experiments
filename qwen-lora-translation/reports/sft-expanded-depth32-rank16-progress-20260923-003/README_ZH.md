# 全32层 rank16 LoRA：第3000步阶段曲线

快照记录 `runs/2026-09-23_sft_expanded_depth32_rank16_02` 的 **3719／6463** 次更新。第3000步完整200条／7236参考译文token验证loss为 **1.26166966**；同数据全32层rank8对应 **1.27597905**。前三个预设节点rank16的验证loss都略低，但还没有生成译文与COMET／BLEU分数。

[训练曲线](training-progress.png)包含逐步训练与验证loss、梯度、耗时、Metal单进程内存和监督token。`manifest.json`所列11份文件SHA、四个验证原件逐字节一致性和图像均已核验。继续到原预定6463步，最终test/challenge保持未使用。
