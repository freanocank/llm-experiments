# From the first 20 terms to the craft example

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

Check which two candidates were supplied in the input, then follow the scoring and generation steps separately. For craft the model generated 制作, outside the supplied pair 合成 and 手艺. The [case file](../negative_correct_cases.json) keeps the original scores and first line.

### Build prompts

[prepare_inputs.py](prepare_inputs.py)

### Score and generate

[run.py](run.py)
