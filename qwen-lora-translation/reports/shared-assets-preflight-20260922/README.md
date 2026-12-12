# Did the full project glossary fit in the prompt?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

We appended the project glossary and style notes to the system instruction, leaving each user message unchanged. Across 200 validation items, the resulting prompts ranged from 400 to 621 tokens. With another 512 tokens reserved for the answer, the longest example required space for 1,133 tokens.

The [token count check](result.json) records the template and hashes. We used the tokenizer alone for this step. See the [six-system comparison in Chinese](../shared-assets-valid-20260924-presentation/README_ZH.md) for measured translation effects.

[Back to reports](../README.md)
