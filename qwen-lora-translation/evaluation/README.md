# Evaluation materials

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Metric settings live in [evaluation.json](../configs/evaluation.json). The 200-row original/SFT/DeepSeek development preview is complete; see the [report](../reports/validation-2026-09-22-v2/README.md). Final test and independent human judgments remain pending.

**COMET and BLEU are required for every cell in the [six-system × two-condition matrix](../configs/comparison_arms.json):** original Qwen, SFT, SFT+GRPO without/with diversity, direct GRPO and DeepSeek V4.1 Flash, each without/with shared project assets. BLEU uses [SacreBLEU](https://github.com/mjpost/sacrebleu) with the Chinese `zh` tokenizer; freeze its installed version and settings before evaluation and save the scoring signature. Compute corpus BLEU rather than averaging sentence BLEU. Each system uses the same frozen test IDs, reference texts and output-processing rules; routine and predeclared challenge tests are reported separately.

BLEU measures overlap with the reference and is not a translation accuracy percentage. Report it alongside COMET, chrF, terminology, placeholder/tag checks and blinded human review; do not merge their raw scores into a single index. Paired uncertainty for BLEU requires recomputing corpus BLEU on each group resample. Dependencies are proposed in [requirements-eval.in](../env/requirements-eval.in); the isolated scoring environment and runners have completed actual validation scoring.

The GRPO design specifies COMET and BLEU rewards; GRPO has not yet run. These remain mandatory final metrics, but held-out score gains alone cannot establish overall translation-quality improvement. Apply the same blinded human and project correctness review to every system; chrF or another related learned metric does not replace that evidence. Final reporting keeps raw COMET and corpus BLEU separate. Primary/secondary contrasts come from the matrix. Blinded A/B review labels are not the matrix system labels.

- [human_review.schema.json](human_review.schema.json) — Schema for one completed blinded human-review record

[Parent](../README.md)
