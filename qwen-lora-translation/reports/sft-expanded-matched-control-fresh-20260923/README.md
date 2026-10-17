# Expanded SFT versus the matched small-data control

English | [中文](README_ZH.md)

This supplement actually ran on all 200 cached translations and scores in 21 groups, without new inference. Source hashes, the exact lr5e-6 adapter provenance, IDs, source text and references were checked. Main analysis and training selection remain unchanged.

| System | COMET | BLEU | chrF |
|---|---:|---:|---:|
| Small-data rank8/lr5e-6, 1,006 rows | 0.83157228 | 42.23533 | 52.70848 |
| Expanded fresh, 6,463 rows | 0.83642388 | 43.67481 | 53.87464 |
| Difference | +0.00485159 | +1.43947 | +1.16616 |
| Paired 95% interval | −0.00042614 to +0.01036894 | +0.02135 to +3.05707 | −0.12332 to +2.54398 |

COMET and chrF intervals include zero; the descriptive BLEU interval is positive. Data size and update budget both increased. This single-seed, repeatedly inspected validation comparison has no multiplicity adjustment and remains below DeepSeek. Final test and challenge were not used.

Original B used lr1e-5. The matched lr5e-6 control is the actual initializer of expanded_continue, which is still training. Analyze both expanded arms in a new report after continuation finishes; preserve this report.

<!-- directory-readme: v1 -->

| File | Purpose |
|---|---|
| [analysis-manifest.json](analysis-manifest.json) | Supplement file hashes |
| [analyze_expanded_sft_matched_control.py](analyze_expanded_sft_matched_control.py) | Frozen analysis source copy |
| [analyze_sft_ablation.py](analyze_sft_ablation.py) | Frozen analysis source copy |
| [bootstrap_deltas.json](bootstrap_deltas.json) | All 2,000 paired group-bootstrap draws |
| `comparison.local.json` (local only) | All 200 aligned translations and scores |
| [frozen_protocol.json](frozen_protocol.json) | Original expanded SFT protocol copy |
| [grpo_client.py](grpo_client.py) | Frozen analysis source copy |
| [input-provenance.json](input-provenance.json) | Input provenance and hash verification |
| [sft_support.py](sft_support.py) | Frozen analysis source copy |
| [summary.json](summary.json) | Matched metrics, intervals and limitations |
