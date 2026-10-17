# 扩大SFT低学习率组：第4000步曲线

[English](README.md) | 中文

阶段快照截至4511／6463步。第4000步完整200条／7236参考token加权验证loss为**1.31307403**；同数据、同一步、原学习率扩大fresh组为**1.30031004**。本组loss仍低于它自己第3000步的1.32829809；终点选点与翻译质量尚未可知。

[训练曲线](training-progress.png)包含loss、梯度、更新时间、Metal内存和监督token，已目视检查；12份快照文件与[manifest](manifest.json)中SHA一致。本阶段没有本组完整200条译文或COMET／BLEU分数。最终test／challenge未使用。
