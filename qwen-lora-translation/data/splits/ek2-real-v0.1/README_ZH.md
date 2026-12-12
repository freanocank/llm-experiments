# 第一版的训练和测试编号如何分开？

[English](README.md) | 中文

<!-- directory-readme: v1 -->

相关文本按组分配。300 条常规测试题来自 23 组，100 条挑战题来自 40 组。这里能查编号和分组，完整游戏文本保存在本地。后续增加的训练样本不在这份初版名单里。

- [监督微调，1,006 条、15 个文本组](train_sft.ids.jsonl)
- [候选译文的分组训练，1,003 条、25 个文本组](train_grpo.ids.jsonl)
- [验证和选择模型，200 条、21 个文本组](valid.ids.jsonl)
- [常规测试，300 条、23 个文本组](test.ids.jsonl)
- [挑战题，100 条、40 个文本组](challenge.ids.jsonl)
- [各集合条数、组数及文件校验值](manifest.json)
- [分组和筛选依据](../../../reports/curation-2026-09-22/README_ZH.md)

[返回上一级](../README_ZH.md)
