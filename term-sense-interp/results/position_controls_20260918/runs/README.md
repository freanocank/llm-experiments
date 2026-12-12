# Which position did the experiment change?

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

The 80 baseline runs repeated earlier prompts for 20 terms to save vectors. The 960 interventions compared blocks 14 and 25 at two positions. One ends the separate line naming the term. The other ends the entire prompt, just before the first translation token. Occurrences inside the sentence stayed untouched.

For same-term replacements at block 25, the average change in the candidate gap was −0.005 at the term line and +1.541 at the answer position. The [report](../FINAL_REPORT.md) compares other-term controls too. On average, the same-term donor had no consistent advantage over those controls.

### Plain text

[qwen7b_base_plain](qwen7b_base_plain/README.md)
