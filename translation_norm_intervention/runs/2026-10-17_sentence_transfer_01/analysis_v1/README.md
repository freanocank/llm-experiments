# When the first token barely shifts

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Doubling the vector for the target word at layer 3 changed 11 of 24 translations. In one, the opening words stayed the same and a date became an apple near the end. The mean KL divergence at the first token was 0.0142777 for this setting.

Each row compares the same 24 validation sentences with and without the intervention. **Text changed** counts any difference in the response. **Mean KL** measures how much the probabilities for the first token changed, averaged over those sentences. A value near zero means the distributions were similar.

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
