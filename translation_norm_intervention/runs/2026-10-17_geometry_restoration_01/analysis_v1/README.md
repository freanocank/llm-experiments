# Restoring a full vector at two positions

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Seven of the 24 validation answers changed when we doubled the vector at the marked word as it entered layer 3. Restoring the original vector at that word as it left layer 3 brought all seven answers back. Restoring a vector at the last token of the prompt after layer 15 still left seven answers different.

Each row compares the same 24 validation sentences with and without the intervention. **Text changed** counts any difference in the response. **Mean KL** measures how much the probabilities for the first token changed, averaged over those sentences. A value near zero means the distributions were similar.

| Scaling | Restoration site and mode | Text changed | Mean KL |
| --- | --- | --- | --- |
| L3 × 2.0 | Prompt end L15 / direction only | 7/24 | 0.488083 |
| L7 × 0.5 | Prompt end L15 / direction only | 8/24 | 0.136212 |
| L3 × 2.0 | Prompt end L15 / full vector | 7/24 | 0.488567 |
| L7 × 0.5 | Prompt end L15 / full vector | 8/24 | 0.136134 |
| L3 × 2.0 | Prompt end L15 / no restoration | 7/24 | 0.500618 |
| L7 × 0.5 | Prompt end L15 / no restoration | 8/24 | 0.14175 |
| L3 × 2.0 | Prompt end L15 / length only | 7/24 | 0.500991 |
| L7 × 0.5 | Prompt end L15 / length only | 8/24 | 0.141664 |
| L3 × 2.0 | Source L3 / direction only | 6/24 | 0.506867 |
| L3 × 2.0 | Source L3 / full vector | 0/24 | 6.87767e-12 |
| L3 × 2.0 | Source L3 / no restoration | 7/24 | 0.500618 |
| L3 × 2.0 | Source L3 / length only | 2/24 | 0.00569773 |
| L7 × 0.5 | Source L7 / direction only | 6/24 | 0.107547 |
| L7 × 0.5 | Source L7 / full vector | 0/24 | 8.93172e-12 |
| L7 × 0.5 | Source L7 / no restoration | 8/24 | 0.14175 |
| L7 × 0.5 | Source L7 / length only | 4/24 | 0.0470134 |

![Comparison by condition](comparison.png)

[All outputs](all-output-review.csv) · [Conditions](condition-summary.csv) · [By word](per-lemma.csv) · [Changed answers](changed-outputs.json) · [Audit](../independent-audit.json) · [Run](../README.md)
