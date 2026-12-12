# Why only 12 of 18 overlapping records matched at first

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

Six old records used the source itself as donor and left the donor ID blank. The comparison treated a blank and an explicit source ID as different. This kept 12 cross-term checks and missed six same-term checks.

Using the source ID in those cases restores all 18 matches. The [final report](../../FINAL_REPORT.md) keeps them separate from new evidence. The analyzer below preserves the earlier version.

### Correction note

[reason.json](reason.json)

### Earlier program and check

[analyze.py](analyze.py) · [validation.json](validation.json)
