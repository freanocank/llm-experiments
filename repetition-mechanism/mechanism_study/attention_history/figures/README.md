# A lower bar means the wording changed sooner

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The bars count how many tokens still matched the original loop. A value of 48 means the old pattern lasted throughout the test. Zero means the very first token differed.

Zero can still mean repetition. With one *craft* example and the loop history hidden at all layers, Instruct immediately switched to writing the character 惊 (“surprise”) over and over. See the [complete outputs](../trial_results.csv) or the [English results table](../runs/README.md).

- **Hiding repeated text or earlier text**  [history_mask.png](history_mask.png)
- **Masking selected or random heads**  [candidate_heads.png](candidate_heads.png)

[Full report in Chinese](../REPORT.md) · [Mechanism study](../../README.md)
