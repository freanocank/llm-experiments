# 扩大SFT低学习率组：第3000步曲线

[English](README.md) | 中文

截至快照为3057／6463步；第3000步的200条／7236参考token加权验证loss为**1.32829809**，同数据扩大fresh组同一步为**1.31575719**。本组从第1000步1.36416666、第2000步1.34005973继续下降。较低学习率前期下降较慢，但尚不能预测最终选点或译文质量。

[曲线图](training-progress.png)含训练loss、完整验证loss、梯度、更新耗时、进程Metal内存和累计监督token；图像已目视检查。11份阶段文件与[manifest](manifest.json)内SHA一致，脚本快照保留在本目录。当前没有本组完整200条译文和COMET／BLEU结果，图表不代表超过DeepSeek。最终test／challenge未触碰。
