# GRPO D: step-250 validation preview

English | [中文](README_ZH.md)

This report independently scores all **200 complete validation translations** saved at formal D step250 using COMET, Chinese corpus BLEU and chrF. Training still uses MetricX reward, with complete candidate text. This preview does not change the checkpoint-selection rule.

| Metric | Original B | D step250 | DeepSeek |
|---|---:|---:|---:|
| COMET ↑ | 0.82941377 | **0.83376565** | 0.84656762 |
| BLEU ↑ | 41.66612 | **43.88730** | 46.34729 |
| chrF ↑ | 52.41027 | **53.71521** | 55.41035 |
| MetricX ↓ | — | 2.95374852 | — |

Versus original B, COMET is +0.00435 (paired 95% interval −0.00079 to +0.00889) and BLEU +2.22119 (+1.20360 to +3.17522). Versus DeepSeek, COMET is −0.01280 (−0.02119 to −0.00493) and BLEU −2.45999 (−3.44752 to −0.88518). Intervals use 21 leakage groups, 2,000 paired resamples, seed42, without multiplicity adjustment.

This is an **intermediate exploratory validation preview** on an inspected development set, not formal D selection. D must finish all1,003 groups and select the minimum mean MetricX checkpoint among its four predeclared points. Final test and challenge remain untouched; human translation review is pending.

The report preserves the checkpoint output hash, all 200 aligned translations and scores. `*.local.json` contains project text and is local only, unavailable from the public Git contents. Charts and the workbook comparison will be updated after formal D completes.

<!-- directory-readme: v1 -->

| File | Content |
|---|---|
| [analyze_sft_ablation.py](analyze_sft_ablation.py) | Frozen analysis source copy |
| [comet_worker.log](comet_worker.log) | COMET scoring worker log |
| `comparison.local.json` (local only) | 200 original translations and record scores |
| [grpo_client.py](grpo_client.py) | Frozen analysis source copy |
| [grpo_reward_worker.py](grpo_reward_worker.py) | Frozen analysis source copy |
| [grpo_rewards.py](grpo_rewards.py) | Frozen analysis source copy |
| [manifest.json](manifest.json) | Sealed file hashes |
| [score_metricx_checkpoint.py](score_metricx_checkpoint.py) | Frozen analysis source copy |
| [sft_support.py](sft_support.py) | Frozen analysis source copy |
| [summary.json](summary.json) | Metrics, paired intervals, source hash and limits |
| `validation_snapshot.local.json` (local only) | 200 original translations and record scores |
