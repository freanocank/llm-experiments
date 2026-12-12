# When the first token barely shifts

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

At layer 3 × 2, changing the target word gave 11/24 different sentences with a mean KL of just 0.0142777. In one example, the answer started exactly the same way and the fruit changed from a date to an apple near the end.

Each row compares 24 responses with the same model before intervention. Text changes count differences anywhere in the response. Mean KL divergence compares only the first-token probability distributions. Values near zero indicate similar probabilities.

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
