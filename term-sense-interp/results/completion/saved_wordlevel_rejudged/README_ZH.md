# 按字面重判时，哪些记录要再看？

[English](README.md) | 中文 · [返回上一级](../README_ZH.md)

<!-- directory-readme: v1 -->

修订后的规则用已有回答比对完整候选。「水壶」和「药水」都有一个「水」字，不能因此判为一致。恰当的同义译法也可能与候选不同，需要放回原句读。这一步只重判旧回答，没有再让模型生成。

### 先查各文件行数

[summary.json](summary.json)

### 原系列模型

[wordlevel_exp224-7b.literal-v2.jsonl](wordlevel_exp224-7b.literal-v2.jsonl) · [wordlevel_exp224.literal-v2.jsonl](wordlevel_exp224.literal-v2.jsonl)

### 其他模型家族

[wordlevel_xfam-llama32-1b.literal-v2.jsonl](wordlevel_xfam-llama32-1b.literal-v2.jsonl) · [wordlevel_xfam-yi15-9b.literal-v2.jsonl](wordlevel_xfam-yi15-9b.literal-v2.jsonl)
