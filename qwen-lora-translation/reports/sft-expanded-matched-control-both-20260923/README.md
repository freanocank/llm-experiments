# Expanded SFT: matched learning-rate control and continuation

English | [中文](README_ZH.md)

All 200 rows across 21 groups were checked from frozen translations and COMET scores without new inference; source provenance and nine analysis-file hashes match.

| System | COMET | BLEU | chrF |
|---|---:|---:|---:|
| Small-data rank8/lr5e-6 (1,006) | 0.83157 | 42.23533 | 52.70848 |
| Expanded fresh (6,463) | 0.83642 | 43.67481 | 53.87464 |
| Expanded continuation (6,463) | 0.83446 | 44.44966 | 54.47295 |
| DeepSeek Flash | 0.84657 | 46.34729 | 55.41035 |

| Difference and paired 95% interval | COMET | BLEU | chrF |
|---|---:|---:|---:|
| fresh−small data | +0.00485 (-0.00043…+0.01037) | +1.43947 (+0.02135…+3.05707) | +1.16616 (-0.12332…+2.54398) |
| continuation−small data | +0.00289 (-0.00185…+0.00748) | +2.21433 (+0.99616…+3.31726) | +1.76447 (+0.81993…+2.70346) |
| continuation−fresh | -0.00196 (-0.00510…+0.00099) | +0.77486 (-0.57940…+1.98117) | +0.59831 (-0.60872…+1.83831) |
| continuation−DeepSeek | -0.01211 (-0.01980…-0.00376) | -1.89763 (-2.87707…-0.07350) | -0.93740 (-1.99379…+0.10841) |

Continuation has COMET 0.00196 below fresh and BLEU 0.77486 above fresh; both paired intervals cross zero. Neither expanded arm exceeds DeepSeek on both COMET and BLEU means. Lower training loss does not establish translation quality.

The small-data lr5e-6 adapter is the actual continuation initializer; original B uses lr1e-5. Fresh versus small data changes both training-set size and update budget. Continuation begins from a development-selected adapter with 1,006 earlier updates. Single seed, repeated development-set exploration, unadjusted 2,000-draw group bootstrap intervals; final test/challenge and human review remain unused.

<!-- directory-readme: v1 -->

| File | Purpose |
|---|---|
| [analysis-manifest.json](analysis-manifest.json) | Sealed file hashes |
| [analyze_expanded_sft_matched_control.py](analyze_expanded_sft_matched_control.py) | Frozen analysis source copy |
| [analyze_sft_ablation.py](analyze_sft_ablation.py) | Frozen analysis source copy |
| [bootstrap_deltas.json](bootstrap_deltas.json) | Paired bootstrap differences |
| `comparison.local.json` (local only) | Full aligned records and scores |
| [frozen_protocol.json](frozen_protocol.json) | Original expansion protocol |
| [grpo_client.py](grpo_client.py) | Frozen analysis source copy |
| [input-provenance.json](input-provenance.json) | Source provenance and hash checks |
| [sft_support.py](sft_support.py) | Frozen analysis source copy |
| [summary.json](summary.json) | Metrics, intervals and limitations |
