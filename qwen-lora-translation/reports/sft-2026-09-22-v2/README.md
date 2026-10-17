English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

# First SFT results

Current rendering. Compared with v1, only axis margins changed; statistics are identical.

Qwen3.5-4B MLX 4-bit, rank 8, final 16 text blocks, 8,116,224 trainable parameters. Real SFT 1,006 records once; validation 200 records across 21 groups. Selected step 1006. Validation cross-entropy: **1.618140 → 1.344215**, a 16.93% decrease, not a translation accuracy measure.

| Step | Validation loss |
|---|---:|
| 0 | 1.618140 |
| 250 | 1.381056 |
| 500 | 1.375407 |
| 750 | 1.354238 |
| 1000 | 1.347294 |
| 1006 | 1.344215 |

Process wall time 735s; summed optimizer-update time 569.97s; training/validation/post-update checks 707.08s. Peak Metal allocation 10.375 GB, not total system RAM. Another model service remained running; no power/energy measurement. All 1,006 steps triggered the fixed norm-1 gradient clip.

All 248 adapter tensors changed; fresh reload loss difference 0 and identical greedy probe tokens. Original base SHA unchanged. Full raw artifacts and checkpoint hashes rechecked.

The modulo-250 runner also evaluated step 1000, absent from the explicit frozen list. Both candidate sets select 1006. Original run code/config/logs remain unchanged; the current runner now follows the explicit list.

Only one seed/epoch. Validation selected the checkpoint; test/challenge, COMET/BLEU and the full matrix are separate stages. Original project translations are not independently certified references.

- summary.json: recomputed statistics and validation-schedule discrepancy.
- loss_curves.png / loss_curves.svg: training and validation loss.
- adapter_artifacts.json: hashes captured before navigation files were added.
- report_provenance.json / report_sft_run.py: exact reporting environment and code.
- [resources/](resources/README.md): per-step gradient/time/memory/token charts and CSV.

![Loss curves](loss_curves.png)

[Parent](../README.md)
