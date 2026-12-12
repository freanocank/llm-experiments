# Why 224 terms produce 1,717 prompts

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

The [counts by condition](dataset_summary.json) give 224 rows in each of conditions 0–6, plus 149 for cond7_glossary_clean. That makes 7 × 224 + 149 = 1,717. Comparing condition 7 with another condition requires matching terms first.

In the [input file](dataset.jsonl), filter by term, compare the prompt across conditions, and then check cand_everyday and cand_gaming. Those fields contain the two proposed candidates. The model’s answers are in [results](../../results/README.md). The [saved revisions](versions/README.md) distinguish prompt changes from changes in term count.
