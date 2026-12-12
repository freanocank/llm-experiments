# What can these tests catch?

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

[Chat positions](test_chat_position.py) checks that the program finds the intended term inside a formatted chat. A missing or repeated match must raise an error. The local 0.5B tokenizer cases can be skipped when the tokenizer is absent.

[Repair tests](test_repair.py) cover scoring, token handling, saved runs and analysis. They can catch inconsistent counting. Whether a synonym fits a sentence requires a [separate review](../results/replication_20260918/review/判读说明.md).
