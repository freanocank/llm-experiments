# 扩大SFT续训：3330步阶段曲线

[English](README.md) | 中文

第3000步的完整200条验证loss为1.31179354，较第2000步1.31130092略升；后续检查点尚未完成，不能据此判定最终选点或译文质量。本报告取3330条完整训练日志与四个验证节点的原始快照，11份文件哈希匹配，图像已目视检查。

<!-- directory-readme: v1 -->

| 文件 | 内容 |
|---|---|
| events_snapshot.jsonl（仅本地） | 阶段原始日志或验证快照 |
| [manifest.json](manifest.json) | 哈希清单 |
| [plot_data.json](plot_data.json) | 阶段原始日志或验证快照 |
| [plot_expanded_sft_progress.py](plot_expanded_sft_progress.py) | 脚本副本 |
| [run_config.json](run_config.json) | 阶段原始日志或验证快照 |
| [train_steps_snapshot.jsonl](train_steps_snapshot.jsonl) | 阶段原始日志或验证快照 |
| [training-progress.png](training-progress.png) | 图像 |
| [training-progress.svg](training-progress.svg) | 图像 |
| [valid_step_0000.json](valid_step_0000.json) | 阶段原始日志或验证快照 |
| [valid_step_1000.json](valid_step_1000.json) | 阶段原始日志或验证快照 |
| [valid_step_2000.json](valid_step_2000.json) | 阶段原始日志或验证快照 |
| [valid_step_3000.json](valid_step_3000.json) | 阶段原始日志或验证快照 |
