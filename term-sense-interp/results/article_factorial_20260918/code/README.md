# How the four groups were assembled

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

The program `run_base_chat.py` generated the one missing group, the base model with chat formatting. The analysis script reads the three existing groups, checks the task wording across all four and counts which answers reached an end marker. Compare those counts with the [report](../REPORT.md).

### New group

[run_base_chat.py](run_base_chat.py)

### Four-way comparison

[analyze_factorial.py](analyze_factorial.py)
