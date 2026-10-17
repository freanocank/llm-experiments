# 全32层 rank16 LoRA：第5000步阶段曲线

此快照记录 `runs/2026-09-23_sft_expanded_depth32_rank16_02` 的 **5196／6463** 次更新。第4000／5000步完整200条、7236参考译文token的验证loss分别为 **1.25536822／1.23535292**；同数据全32层rank8对应 **1.26658757／1.24759520**。前五个预设验证点的rank16 loss均较低，但生成译文及COMET／BLEU尚未完成。

[训练曲线](training-progress.png)记录100步加权训练loss、验证loss、梯度、更新时间、单进程Metal内存和监督token。`manifest.json`列出的13份文件SHA及六个验证原件逐字节核验通过，图像已目视检查。按原协议继续至6463步，test/challenge未用。
