# Why 224 terms produce 1,717 prompts

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

Conditions 0–6 each cover 224 terms. Condition 7, `cond7_glossary_clean`, covers 149 of them. The [counts by condition](dataset_summary.json) add up to 7 × 224 + 149 = 1,717 prompts. When comparing condition 7 with another condition, use the terms they have in common.

Open the [input file](dataset.jsonl) and search for a `term` such as *ace*. Compare the `prompt` fields to see which words changed across conditions. The fields `cand_everyday` and `cand_gaming` contain the two translations we chose to score. To see what the model actually wrote, follow the [results guide](../../results/README.md). To check which prompts an earlier run used, compare the [saved revisions](versions/README.md).
