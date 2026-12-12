# 生成为什么会结束？

[English](README.md) | 中文 · [返回上一级](../README_ZH.md)

<!-- directory-readme: v1 -->

程序沿用选定的例句和逐步选择最高分词元的规则，放宽长度上限。对照[逐条回答](../observations.jsonl)时，要区分模型自己输出结束标记和程序达到上限后截断。

### 生成程序

[run_longgen.py](run_longgen.py)
