# Layer 7 at three positions

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Where we halved the vector at layer 7 mattered. At a function word, like an article or a preposition, all 24 answers stayed the same. At the target word, one answer changed. At the last token of the prompt, two changed.

Each row compares the same 24 validation sentences with and without the intervention. **Text changed** counts any difference in the response. **Mean KL** measures how much the probabilities for the first token changed, averaged over those sentences. A value near zero means the distributions were similar.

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
