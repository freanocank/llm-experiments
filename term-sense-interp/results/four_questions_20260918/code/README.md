# From the first 20 terms to the craft example

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

The input builder stores two translations for scoring. For *craft* it chose 合成 (“combine”) and 手艺 (“skill”). The model wrote 制作 (“make”). Follow the scoring and generation steps separately, then check the first line and all three scores in the [case file](../negative_correct_cases.json).

### Build prompts

[prepare_inputs.py](prepare_inputs.py)

### Score and generate

[run.py](run.py)
