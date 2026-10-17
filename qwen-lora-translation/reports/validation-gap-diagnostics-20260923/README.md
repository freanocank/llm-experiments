# Development-set gap diagnostic

English | [中文](README_ZH.md)

This is an exploratory analysis of the same 200 validation records. The read-only script `scripts/analyze_validation_gap.py` checks segment IDs, source/reference text and the hashes of five inputs before comparing per-row COMET scores. The full module and length-bin results are in [summary.json](summary.json).

| Arm | Mean COMET difference from DeepSeek | Per-row win/tie/loss | 1–10 words (106) | 11–25 words (30) | 26+ words (64) |
|---|---:|---:|---:|---:|---:|
| D GRPO selected | −0.01291 | 80/5/115 | −0.02107 | +0.00059 | −0.00574 |
| Expanded SFT fresh | −0.01014 | 80/7/113 | −0.01231 | −0.00802 | −0.00755 |
| Expanded SFT continue | −0.01211 | 80/5/115 | −0.01536 | −0.01404 | −0.00581 |

D's largest module gaps include UI misc (21 records, −0.03742) and mechanics tooltips (23, −0.01813), while event narratives (22) are near zero (−0.00053). Some worst-gap IDs concern names and UI strings; these are review priorities, not certified translation errors. Module, length and content are confounded. No subgroup intervals or multiplicity correction are provided, and this reused development set cannot establish final quality. The independent test/challenge sets remain untouched.

A read-only exact-string check of the 6,463 training sources found three occurrences of `Caer Suvio` and seven of `Molag Bal`, but none of `Razor King`, `Falen Mar`, `Bal Fell`, or `Tel Branora`. Some names were sparsely seen and not reliably reproduced; others were absent as exact strings. This is not a complete terminology-recall audit.
