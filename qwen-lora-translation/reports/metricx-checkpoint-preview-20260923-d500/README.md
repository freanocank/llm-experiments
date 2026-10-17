# GRPO D: step-500 validation preview

English | [中文](README_ZH.md)

All **200 complete translations** saved at formal D step500 were scored independently. Training reward is MetricX; this report also scores COMET, Chinese corpus BLEU and chrF. The predeclared minimum-MetricX checkpoint rule is unchanged.

| Metric | Original B | D step250 | D step500 | DeepSeek |
|---|---:|---:|---:|---:|
| COMET ↑ | 0.82941377 | 0.83376565 | **0.83315308** | 0.84656762 |
| BLEU ↑ | 41.66612 | 43.88730 | **43.41707** | 46.34729 |
| chrF ↑ | 52.41027 | 53.71521 | **53.56892** | 55.41035 |
| MetricX ↓ | — | 2.95374852 | **2.88786216** | — |

Relative to step250, MetricX improves by0.06589 while COMET falls0.00061 and BLEU falls0.47023. Relative to original B, COMET is+0.00374 (paired 95% interval −0.00127 to+0.00839), BLEU+1.75095 (+0.37166 to+2.90935). Relative to DeepSeek, COMET is−0.01341 (−0.02300 to−0.00409), BLEU−2.93022 (−4.06116 to−1.37282). Intervals use21 leakage groups and2,000 paired draws, seed42, without multiplicity adjustment.

This repeatedly inspected development-set preview is intermediate. D must still complete steps750 and1003; no checkpoint has yet been selected, and the rule will not be changed based on COMET/BLEU. Final test/challenge and human translation review remain pending.

The report preserves the source hash and all200 aligned translations and scores. `*.local.json` contains project text and remains local only, unavailable from public Git contents. The complete trajectory and translations will enter the Excel reviewer workbook after formal D completes.

<!-- directory-readme: v1 -->

| File | Content |
|---|---|
| [analyze_sft_ablation.py](analyze_sft_ablation.py) | Frozen analysis source copy |
| [comet_worker.log](comet_worker.log) | COMET worker log |
| `comparison.local.json` (local only) | Complete validation translations and record scores |
| [grpo_client.py](grpo_client.py) | Frozen analysis source copy |
| [grpo_reward_worker.py](grpo_reward_worker.py) | Frozen analysis source copy |
| [grpo_rewards.py](grpo_rewards.py) | Frozen analysis source copy |
| [manifest.json](manifest.json) | Sealed file hashes |
| [score_metricx_checkpoint.py](score_metricx_checkpoint.py) | Frozen analysis source copy |
| [sft_support.py](sft_support.py) | Frozen analysis source copy |
| [summary.json](summary.json) | Metrics, paired intervals and source hashes |
| `validation_snapshot.local.json` (local only) | Complete validation translations and record scores |
