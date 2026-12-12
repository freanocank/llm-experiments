# 为什么 18 条重复记录最初只对上了 12 条？

[English](README.md) | 中文 · [返回上一级](../README_ZH.md)

<!-- directory-readme: v1 -->

旧记录中有 6 条直接使用来源本身的状态，供体编号留空。比较程序把空值和显式填写的来源编号当成两个不同对象，结果只认出了 12 条跨词对照，漏了 6 条同词替换。

这类记录统一以来源编号比对后，18 条都对上了。[最终报告](../../FINAL_REPORT.md)把这些重复测量单列，避免多算证据。下方保留修改前的分析程序。

### 修订原因

[reason.json](reason.json)

### 修订前程序和检查记录

[analyze.py](analyze.py) · [validation.json](validation.json)
