# How many tokens could COMET read?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

22 September 2026. The position table supported 512 tokens. Preprocessing kept at most **510 tokens including special markers**. The previous check stopped only above 512, so inputs of 511 or 512 could be truncated.

The [audit](result.json) found all 1,600 existing validation translations, sources and references within 510 tokens. The training candidates that triggered the failure were lost before saving, so this audit cannot reconstruct them.

[Check program](check_comet_capacity.py) · [Failure and follow-up in Chinese](../../docs/12-COMET长度限制与停止记录.md)

[Back to reports](../README.md)
