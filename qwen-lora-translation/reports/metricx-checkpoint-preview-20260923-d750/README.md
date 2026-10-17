# GRPO D: step-750 validation preview

English | [中文](README_ZH.md)

All 200 saved validation translations at formal D step 750 were scored independently. Training uses MetricX; this report also measures COMET, Chinese corpus BLEU and chrF. The four-checkpoint minimum-MetricX selection rule is unchanged.

| Metric | Original B | D250 | D500 | D750 | DeepSeek |
|---|---:|---:|---:|---:|---:|
| COMET ↑ | 0.82941 | 0.83377 | 0.83315 | **0.83365** | 0.84657 |
| BLEU ↑ | 41.66612 | 43.88730 | 43.41707 | **43.34261** | 46.34729 |
| chrF ↑ | 52.41027 | 53.71521 | 53.56892 | **53.56448** | 55.41035 |
| MetricX ↓ | — | 2.95375 | 2.88786 | **2.91769** | — |

Relative to D500, MetricX is 0.02983 higher (worse), COMET is 0.00050 higher, and BLEU is 0.07446 lower. The metrics do not move together. Versus original B, COMET is +0.00424 and BLEU +1.67650. Versus DeepSeek, COMET is -0.01292 and BLEU -3.00468. Paired intervals use 21 isolated groups, 2,000 resamples, seed 42, without multiplicity adjustment.

This repeatedly inspected development-set preview is intermediate. D must finish step 1003 before the predeclared MetricX-based selection. Final test/challenge and human review remain unused. `*.local.json` contains project text and remains local only. The complete trajectory and translations will enter the Excel reviewer workbook after formal D completes.

<!-- directory-readme: v1 -->

| File | Content |
|---|---|
| [analyze_sft_ablation.py](analyze_sft_ablation.py) | Frozen analysis source copy |
| [comet_worker.log](comet_worker.log) | COMET worker log |
| `comparison.local.json` (local only) | Complete translations and record scores |
| [grpo_client.py](grpo_client.py) | Frozen analysis source copy |
| [grpo_reward_worker.py](grpo_reward_worker.py) | Frozen analysis source copy |
| [grpo_rewards.py](grpo_rewards.py) | Frozen analysis source copy |
| [manifest.json](manifest.json) | Sealed file hashes |
| [score_metricx_checkpoint.py](score_metricx_checkpoint.py) | Frozen analysis source copy |
| [sft_support.py](sft_support.py) | Frozen analysis source copy |
| [summary.json](summary.json) | Metrics, paired intervals and source hashes |
| `validation_snapshot.local.json` (local only) | Complete translations and record scores |
