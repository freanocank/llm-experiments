# 哪一版数据训练了 Seed44？

[English](README.md) | 中文

<!-- directory-readme: v1 -->

[第一版](ek2-expanded-sft-v1/README_ZH.md)保留原来 1,006 条，补入 5,457 条，共 6,463 条。[第二版](ek2-expanded-sft-v2-lore-ui/README_ZH.md)再加 272 条设定说明和 193 条界面文本，共 6,928 条。选中的模型用第二版做监督微调，随后使用 `ek2-real-v0.1` 里的 1,003 条做 GRPO。两版导出时写下的说明只记录当时的准备状态。

检查数据泄漏时，曾在一份弃用草稿中找到 3 个挑战集编号。复核[训练输入与修订说明](../../configs/challenge100_isolation_amendment_20261012.json)后，确认实际训练集没有用到这 3 条。完整配对索引、训练正文和参考译文均保留在本地。

- [ek2-expanded-sft-v1/](ek2-expanded-sft-v1/README_ZH.md) — 第一次扩充的筛选方法和字段
- [ek2-expanded-sft-v2-lore-ui/](ek2-expanded-sft-v2-lore-ui/README_ZH.md) — 第二次扩充的范围和处理代码
- [ek2-sft-v3-curated-pilot-20260923/](ek2-sft-v3-curated-pilot-20260923/) — 第三版筛选试验的代码
- [ek2-sft-v4-luna-selection-pilot-20260923/](ek2-sft-v4-luna-selection-pilot-20260923/) — 第四版筛选试验的首次记录
- [ek2-sft-v4-luna-selection-pilot-attempt02-20260923/](ek2-sft-v4-luna-selection-pilot-attempt02-20260923/) — 第四版筛选试验的第二次记录
- [ek2-coverage-preference-v2-20261003/](ek2-coverage-preference-v2-20261003/README_ZH.md) — 后续偏好训练的数据准备

[返回数据说明](../README_ZH.md)
