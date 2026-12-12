# 两个表的分数为什么不一样？

[English](README.md) | 中文 · [返回上一级](../README_ZH.md)

<!-- directory-readme: v1 -->

完整候选计分会把指定译法接到输入后面，逐词元计算。逐层读数看的是不同阶段对候选开头的偏好。字面匹配还要看真正生成的第一行是否恰好等于候选。遇到同义表达，两个候选都没命中也可能译对。

### 候选计分与条件比较

[candidate_scores.csv](candidate_scores.csv) · [paired_condition_differences.csv](paired_condition_differences.csv) · [primary_readout.csv](primary_readout.csv)

### 逐层读数与内部替换

[lens_curves.csv](lens_curves.csv) · [patching.json](patching.json)

### 首行匹配与逐词记录

[freegen_literal_v2.json](freegen_literal_v2.json) · [wordlevel_exp224-7b.literal-v2.jsonl](wordlevel_exp224-7b.literal-v2.jsonl) · [wordlevel_exp224.literal-v2.jsonl](wordlevel_exp224.literal-v2.jsonl)
