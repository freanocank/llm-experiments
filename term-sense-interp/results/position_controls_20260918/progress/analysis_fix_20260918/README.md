# Why only 12 of 18 overlapping records matched at first

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

In six older records the source sentence also supplied the replacement vector, so the field identifying the donor was blank. Later records named the same source explicitly. A direct comparison of those fields found the 12 cross-term matches but missed all six same-term matches.

Filling in the source ID for those six cases recovered all 18 matches. The [final report](../../FINAL_REPORT.md) counts them as repeated measurements. The earlier comparison code is preserved below.

### Correction note

[reason.json](reason.json)

### Earlier program and check

[analyze.py](analyze.py) · [validation.json](validation.json)
