# 24 paired comparisons · Both 7B validation changes at the target word involved palm

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

These are the original 24 validation sentences. Each row compares against the same model without intervention. **Text changed** counts any difference in the answer. **KL divergence** compares the probability distributions for the first generated token. Values closer to zero mean more similar distributions. Neither measure grades translations.

At the target word, each of the two settings selected on 1.5B changed one of the 24 former validation outputs. 棕榈 became 棕榈树 (palm tree), and 手掌 became 掌心 (palm of the hand). Both kept the same sense. These two settings cannot tell us how the models compare across layers.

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
