# Did the full project glossary fit in the prompt?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Across 200 validation sources, the local tokenizer counted 400 to 621 prompt tokens after adding project guidance. The longest prompt plus the 512-token output allowance totaled 1,133 tokens. Only the system instruction gained the shared suffix. User messages stayed the same.

The [input check](result.json) records the template and hashes. It ran no translation model. See the [six-system comparison in Chinese](../shared-assets-valid-20260924-presentation/README_ZH.md) for measured translation effects.

[Back to reports](../README.md)
