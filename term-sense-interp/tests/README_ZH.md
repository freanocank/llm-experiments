# 测试能查出哪些问题？

[English](README.md) | 中文 · [术语选义](../README_ZH.md) / `tests/`

<!-- directory-readme: v1 -->

[聊天输入定位测试](test_chat_position.py)检查加上聊天模板后能否找到原来的术语。找不到或出现多处匹配时，程序应该报错。缺少本地 0.5B 分词器时，相关用例会跳过。

[修复回归测试](test_repair.py)覆盖评分、词元处理、运行记录和统计分析。程序能查出计数错误，判断同义词是否合乎原句还要[单独审读译文](../results/replication_20260918/review/判读说明.md)。
