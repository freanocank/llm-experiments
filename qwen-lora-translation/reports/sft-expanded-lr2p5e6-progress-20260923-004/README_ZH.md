# 扩大SFT低学习率组：第5000步曲线

[English](README.md) | 中文

阶段快照截至5044／6463步。第5000步完整200条／7236参考token加权验证loss为**1.30688255**；同数据、同一步、原学习率扩大fresh组为**1.28919514**。本组自己的loss仍逐节点下降，但差距尚不能换算成翻译质量。预设第6000／6463步和完整译文评分仍待完成。

[训练曲线](training-progress.png)包括训练与验证loss、梯度、耗时、Metal内存、监督token；图像已目视检查，13份快照文件SHA与[manifest](manifest.json)相符。最终test／challenge未使用。
