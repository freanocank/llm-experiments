# Paired rank16 versus rank8 validation comparison

Same 200 rows and 21 leakage groups. The complete reports supply per-row COMET; BLEU and chrF are recomputed on the same rows. Actual training order, dataset, and runtime provenance hashes match; rank is the only training-value change.

| Difference | COMET | BLEU | chrF |
|---|---:|---:|---:|
| rank16 − rank8 | −0.00081 [−0.00452, +0.00287] | +0.25271 [−0.47236, +1.22224] | +0.21970 [−0.24210, +0.85840] |
| rank16 − DeepSeek | −0.01095 [−0.01769, −0.00364] | −2.41978 [−3.41551, −0.80940] | −1.31601 [−2.49633, −0.22125] |

Brackets are descriptive 95% paired bootstrap intervals over 21 leakage groups (2,000 draws, seed 42), with no multiple-comparison correction. `comparison.local.json` retains every translation and COMET score, and `bootstrap_deltas.json` retains all draw differences. All five sealed report hashes were checked. Development validation has been viewed repeatedly; final test/challenge data were not used.
