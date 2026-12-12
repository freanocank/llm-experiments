# Did leaving a loop restore a normal answer?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The values count consecutive matching tokens before the first change. Zero means the first token differed. At 48 the original pattern still held when observation ended. Check [actual continuations](../REPORT.md) for new repetitions.

**Compare masking loop history with masking other positions**

[history_mask.png](history_mask.png)

**Compare selected heads with random ones**

[candidate_heads.png](candidate_heads.png)

[Back to the mechanism study](../../README.md)
