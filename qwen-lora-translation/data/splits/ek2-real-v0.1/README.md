# How were the first training and test sets separated?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Related texts stayed together. The 300 regular test items span 23 groups and the 100 challenge items span 40 groups. These original ID lists exclude later additions to training. The full text stays local.

- [Supervised training with 1,006 items in 15 text groups](train_sft.ids.jsonl)
- [GRPO training with 1,003 items in 25 text groups](train_grpo.ids.jsonl)
- [Validation and selection with 200 items in 21 text groups](valid.ids.jsonl)
- [Regular test with 300 items in 23 text groups](test.ids.jsonl)
- [Challenge set with 100 items in 40 text groups](challenge.ids.jsonl)
- [Counts and checksums](manifest.json)
- [Grouping and selection](../../../reports/curation-2026-09-22/README.md)

[Back to the parent guide](../README.md)
