# 224 个词怎么得到 1,717 条提示？

[English](README.md) | 中文 · [返回上一级](../README_ZH.md)

<!-- directory-readme: v1 -->

[分组统计](dataset_summary.json)显示，条件 0 到 6 各有 224 行，条件 7（cond7_glossary_clean）另有 149 行。合计 7 × 224 + 149 = 1,717。要和条件 7 做比较，先按术语找出双方都有的记录。

打开[输入文件](dataset.jsonl)，先按 term 找到同一个词，再对照各条件的 prompt。cand_everyday 和 cand_gaming 是预先选定的候选。模型实际的回答在[结果目录](../../results/README_ZH.md)。查某次运行到底用了哪版输入，见[历次版本](versions/README_ZH.md)。
