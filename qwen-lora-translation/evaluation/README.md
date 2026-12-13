# Interpreting automatic scores and human review

English | [中文](README_ZH.md) · [Game translation](../README.md) / `evaluation/`

<!-- directory-readme: v1 -->

Consider two Chinese renderings of “Nord” in the [project guidance](../resources/shared-project-assets-20260922/prompt_suffix.txt). 诺德 transliterates the name. 诺德人 adds 人 (“person”). That one character changes how closely the translation matches the reference. Whether it belongs in the sentence depends on what “Nord” refers to.

## Read each metric separately

| Metric | What it measures | Reading the score |
|---|---|---|
| COMET | A model estimates quality from source, translation and reference | A score of 0.86 does not mean 86% of lines are correct. If any complete output exceeds capacity, we omit that system’s COMET mean for the set. |
| BLEU | Overlap of consecutive tokens with the reference | SacreBLEU uses `zh` tokenization. Compute corpus BLEU anew for each group resample. Averaging sentence scores gives a different quantity. |
| chrF | Overlap of consecutive characters with the reference | Word choice also changes character overlap. Reference errors can affect all three metrics. |

The [original evaluation settings](../configs/evaluation.json) and [six-system, two-condition design](../configs/comparison_arms.json) record early requirements. [Seed44 training](../configs/grpo_half_lr_seed44_20260927.json) used MetricX for the quality reward. BLEU influenced both training and evaluation. Check which models, items and rounds actually ran before comparing stages.

## Check the denominator

- [200 validation items](../reports/validation-2026-09-22-v2/README.md) informed checkpoint selection. Their scores describe development performance.
- [300 regular items](../reports/independent-test300-20260927/summary.json) span 23 groups. Seeds 42 and 43 repeated text on the same source. The [capacity check](../reports/independent-test300-20260927/full-text-capacity.json) explains the missing means.
- [100 challenge items](../reports/challenge100-20261012/summary.json) span 40 groups. Three local systems translated each once and DeepSeek ten times, yielding 1,300 translations of the same 100 sources. Intervals for differences account for text groups and repeated rounds.

The [blind review schema](human_review.schema.json) keeps model names hidden. Reviewers can choose A, B, a tie or unjudgeable, then record error types and severity. A and B are anonymous display positions. We have recorded how to sample the translations. Independent reviewers have yet to complete the blinded comparison.

[Back to the translation study](../README.md)
