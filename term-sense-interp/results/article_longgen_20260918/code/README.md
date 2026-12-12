# Did the model stop on its own?

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

The script kept the original examples and the rule for choosing the next token. It raised the limit to 1,024 tokens. The [six responses](../observations.jsonl) show which runs produced an end marker and which reached the limit.

### Generation program

[run_longgen.py](run_longgen.py)
