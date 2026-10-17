# 扩大语料续训部分曲线

[English](README.md) | 中文

训练中按完整日志行复制的不可变阶段快照。图中训练loss／奖励不等于翻译质量；截至2196步／组。独立200条译文质量须以COMET/BLEU评分报告为准。已逐项核验10个文件SHA，图像已目视检查。

<!-- directory-readme: v1 -->

| 文件 | 内容 |
|---|---|
| events_snapshot.jsonl（仅本地） | 原始阶段日志和验证快照 |
| [manifest.json](manifest.json) | 文件哈希清单 |
| [plot_data.json](plot_data.json) | 原始阶段日志和验证快照 |
| [plot_expanded_sft_progress.py](plot_expanded_sft_progress.py) | 绘图源码副本 |
| [run_config.json](run_config.json) | 原始阶段日志和验证快照 |
| [train_steps_snapshot.jsonl](train_steps_snapshot.jsonl) | 原始阶段日志和验证快照 |
| [training-progress.png](training-progress.png) | 训练图像 |
| [training-progress.svg](training-progress.svg) | 训练图像 |
| [valid_step_0000.json](valid_step_0000.json) | 原始阶段日志和验证快照 |
| [valid_step_1000.json](valid_step_1000.json) | 原始阶段日志和验证快照 |
| [valid_step_2000.json](valid_step_2000.json) | 原始阶段日志和验证快照 |
