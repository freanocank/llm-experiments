# 从游戏文本到训练集和测试集

[English](README.md) | 中文 · [游戏翻译微调](../README_ZH.md) / `data/`

<!-- directory-readme: v1 -->

中文包和英文模组分别保存。按文件路径和键名对齐后，我们按事件和剧情把相关文本归组。组内句子可能只差一个变量，随机拆行可能让模型在训练时见过近似的测试题。[配对结果](../reports/alignment-2026-09-21/README_ZH.md)和[分组结果](../reports/curation-2026-09-22/README_ZH.md)分别记录这两步。

**为什么有两种训练条数？** 第一版分出 1,006 条监督微调数据、1,003 条 GRPO 数据、200 条验证题、300 条常规题和 100 条挑战题。后来只扩大了这里所说的监督微调集，先到 6,463 条，再到 6,928 条。统计不同版本时不要把前后两版相加。复核 Seed44 时以[实际训练记录](../configs/grpo_half_lr_seed44_20260927.json)为准。

公开仓库可以核对编号、筛选方法和部分汇总。原始游戏包和完整双语文本留在本地。项目译文的审核状态和历史英文版本是否完全一致仍有待确认。

- [raw/](raw/README_ZH.md) — 了解中英文分别来自哪里
- [prepared/](prepared/README_ZH.md) — 区分各版训练集和未采用的草稿
- [splits/](splits/README_ZH.md) — 按编号复查第一版的分组
- [examples/](examples/README_ZH.md) — 看三条自编样例的字段格式
- [synthetic/](synthetic/README_ZH.md) — 查看已停用的 370 条合成样本方案
