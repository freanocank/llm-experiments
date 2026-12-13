# What can these tests catch?

English | [中文](README_ZH.md) · [Word sense](../README.md) / `tests/`

<!-- directory-readme: v1 -->

The [chat formatting tests](test_chat_position.py) check whether the program can still find the term after adding a chat template. If it finds no match or several matches, it should report an error. Tests that need the 0.5B tokenizer skip those cases when the local files are missing.

The [regression tests](test_repair.py) cover scoring, token handling, saved runs and analysis. For a different kind of check, the [translation review notes](../results/replication_20260918/review/判读说明.md) explain how reviewers considered synonyms in the original sentences.
