# 本地化 LLM 实验

[English](../README.md) | 中文

<!-- directory-readme: v1 -->

保存翻译与语言模型行为研究的代码、冻结输入输出、失败记录、分析和图表。每个研究目录分别说明自己的批次、证据和限制。

| 研究目录 | 问题与当前证据 |
|---|---|
| [repetition-mechanism](../repetition-mechanism/README_ZH.md) | 输入结构、示例、FFN 和注意力怎样影响重复生成与停止？行为与机制研究按独立批次保留。 |
| [term-sense-interp](../term-sense-interp/README_ZH.md) | 语境怎样影响游戏术语的义项选择？包含跨模型比较、干预和位置对照。 |
| [qwen-lora-translation](../qwen-lora-translation/README_ZH.md) | 项目 SFT／GRPO 能否改善游戏翻译？固定 Seed44 在 100 条挑战题上领先，此前 300 条对照仍落后 DeepSeek，不主张全面胜出。 |
| [translation_norm_intervention](../translation_norm_intervention/README_ZH.md) | 缩放一个残差向量，是否影响译义选择和后续计算？完成了任务形式准入的 1.5B CPU FP32 回退研究：60条合成样本。缩放会改变偏好和部分译词，未证明稳定质量提升；7B失败单独保留。 |

Git 收录小型文本证据、配置、日志和图表。模型、运行环境、大型向量及私人原始语料／评价文件留在本地，见[附件可用性](artifacts/README.md)和[维护与验证](docs/维护指南.md)。普通克隆不含数值重分析需要的全部向量。历史计划和未完成批次保留各自日期与使用边界。
