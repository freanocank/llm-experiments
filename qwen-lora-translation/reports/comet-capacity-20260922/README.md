# How many tokens could COMET read?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

On 22 September 2026 we found a mismatch between the model and its preprocessor. The model had room for 512 positions, but preprocessing kept at most **510 tokens including special markers**. Our original check let inputs of 511 or 512 tokens through, so the scorer could miss the end of the text.

The [audit](result.json) found all 1,600 existing validation translations, sources and references within 510 tokens. We could not check the specific training candidates that caused the failure because the run stopped before saving them.

[Check program](check_comet_capacity.py) · [Failure and follow-up in Chinese](../../docs/12-COMET长度限制与停止记录.md)

[Back to reports](../README.md)
