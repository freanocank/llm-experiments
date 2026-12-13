# 同样的两种缩放，换任务后还会怎样？

[English](README.md) | [中文](README_ZH.md) · [残差向量](../README_ZH.md) / `extension_reports/`

<!-- directory-readme: v1 -->

**同一句里的 date，让模型翻整句时译成「枣」，只翻这一个词时却译成「葡萄」。** 换回原向量能把「葡萄」这个错误答案也带回来。

[2026 年 10 月 17 日的三项对照](2026-10-17/README_ZH.md)沿用 60 个句子。先换成 7B，让它只翻目标词。再让 1.5B 翻整句。最后在 1.5B 里换回向量，检查答案能否回到原样。

- 想看「枣」怎样变成「苹果」，先对照[原句和译文](2026-10-17/selected-case-review.csv)。
- 想核对次数，看[按条件统计的结果](2026-10-17/descriptive-summary.json)和[各次运行](../runs/README_ZH.md)。同一句可以重复出现在不同设置下。
