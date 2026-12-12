# 24 paired comparisons · What changed in full sentences?

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

These are the original 24 validation sentences. Each row compares against the same model without intervention. **Text changed** counts any difference in the answer. **KL divergence** compares the probability distributions for the first generated token. Values closer to zero mean more similar distributions. Neither measure grades translations.

14 of 24 sentences changed at layer 7 × 0.5 and 11 at layer 3 × 2. Rephrasing a description of palm leaves and changing a date into an apple each counted once. Only the latter example replaced the fruit.

| Scaling | Position | Text changed | Mean KL |
| --- | --- | --- | --- |
| L3 × 2.0 | Function word | 3/24 | 0.000999079 |
| L7 × 0.5 | Function word | 8/24 | 0.00289129 |
| L3 × 2.0 | Prompt end | 21/24 | 1.92091 |
| L7 × 0.5 | Prompt end | 19/24 | 2.04323 |
| L3 × 2.0 | Target word | 11/24 | 0.0142777 |
| L7 × 0.5 | Target word | 14/24 | 0.00994307 |

![Comparison by condition](comparison.png)

[All outputs](all-output-review.csv) · [Conditions](condition-summary.csv) · [By word](per-lemma.csv) · [Changed answers](changed-outputs.json) · [Audit](../independent-audit.json) · [Run](../README.md)
