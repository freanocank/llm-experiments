# 扩大SFT rank16 阶段训练曲线

[English](README.md) | 中文

此快照截取 `expanded_rank16` 第1945／6463步，包含逐步训练日志、200条完整验证数据及六面板曲线。第1000步参考译文token加权验证loss为 **1.33848480**；同训练数据、相同节点的rank8扩大fresh为 **1.34898795**。这只说明该节点loss较低，尚无此组完整译文、COMET或BLEU，不能据此判定rank16更好。

原始第1945步之前的记录和验证快照均保存在本目录；`manifest.json`中的9份文件SHA已核验，图像已目视检查。训练仍在原run中继续，最终test/challenge未使用。
