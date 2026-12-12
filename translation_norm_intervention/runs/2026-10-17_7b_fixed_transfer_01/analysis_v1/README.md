# Layer 7 at three positions

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Compare the three rows for layer 7 × 0.5. All 24 answers stayed the same at the function word. One changed at the target word and two at the end of the prompt. Any difference in wording counts.

Each row compares 24 responses with the same model before intervention. Text changes count differences anywhere in the response. Mean KL divergence compares only the first-token probability distributions. Values near zero indicate similar probabilities.

| Scaling | Position | Text changed | Mean KL |
| --- | --- | --- | --- |
| L3 × 2.0 | Function word | 0/24 | 0.000745882 |
| L7 × 0.5 | Function word | 0/24 | 0.00320411 |
| L3 × 2.0 | Prompt end | 0/24 | 0.0197463 |
| L7 × 0.5 | Prompt end | 2/24 | 0.056671 |
| L3 × 2.0 | Target word | 1/24 | 0.0607008 |
| L7 × 0.5 | Target word | 1/24 | 0.0738354 |

![Comparison by condition](comparison.png)

[All outputs](all-output-review.csv) · [Conditions](condition-summary.csv) · [By word](per-lemma.csv) · [Changed answers](changed-outputs.json) · [Audit](../independent-audit.json) · [Run](../README.md)
