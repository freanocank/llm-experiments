# Residual-norm intervention: descriptive results

English | [中文](README_ZH.md)

Completed on Qwen/Qwen2.5-1.5B-Instruct, unquantized CPU FP32. The original 7B paths failed engineering gates or loading; this is an independently reported smaller-model fallback.

Task form was qualified before interventions: 36/36 exploratory baselines met the frozen short-Chinese-output proxy. Across all clean baselines, 60/60 met that proxy; the held-out subset was 24/24. This is independent of sense correctness; all cases are retained.

Sixty synthetic cases / ten lemmas produced 1,782 design records: 60 clean baselines, 54 smoke cells, 12 terminal controls, 1,512 exploratory cells and 144 held-out validation interventions. The 252 alpha=1 exploration rows explicitly reuse their baseline. Smoke cases overlap exploration; they are not six extra independent cases.

Selection used only 36 exploratory sentences and was frozen before all validation generation. Validation contains 24 sentences in four held-out lemmas, with target, function-word and readout controls. Layers are zero based. No training or new model download occurred.

| Layer / alpha | Mean delta total margin | Mean delta mean margin | Text changed / 24 | Accepted-form matches, clean to changed / 24 |
|---|---:|---:|---:|---:|
| 3 / 2.0 | -2.8937 | -2.4449 | 7 | 17 to 15 |
| 7 / 0.5 | -0.0530 | +0.0856 | 8 | 17 to 20 |

Positive total-margin changes favor the canonical accepted candidate under this scoring rule. They do not establish improved generated translation. Unequal candidate lengths make total and per-token mean margins different measurements. Accepted-form counts are automatic substring diagnostics; no independent human semantic review was performed.

Largest held-out target-position score changes (selection of examples is descriptive, after measurement):

| Sample | Layer / alpha | Raw decoded output | Delta total margin |
|---|---:|---|---:|
| date_fruit_01 | 3 / 2.0 | 日期 | -16.3528 |
| date_fruit_02 | 3 / 2.0 | 日期 | -8.7729 |
| palm_hand_01 | 3 / 2.0 | 手 | -7.1939 |
| date_fruit_03 | 3 / 2.0 | 葡萄 | -5.2092 |
| mouse_animal_03 | 3 / 2.0 | 老鼠 | -4.7901 |
| club_weapon_02 | 3 / 2.0 | 棒球棒 | -4.7088 |


- [Summary](summary.json) and [independent validation](independent-validation.json).
- [All 1,782 output records with empty human-review columns](all-output-review.csv).
- [Condition statistics](condition-summary.csv) and [held-out lemma statistics](validation-by-lemma.csv).
- [Exploration](figures/exploration.png), [position controls](figures/validation.png), [module trajectories](figures/trajectories.png), [shared-prefix KL](figures/shared-prefix.png).

The full next-token vectors are local attachments indexed by SHA-256; later candidate-token probabilities remain measured raw outputs. The independent validation recomputes first-token probabilities/KL and verifies arithmetic, design coverage, frozen selection and technical checks. It does not repeat model inference or certify semantics. Failed and interrupted batches remain in the run/diagnostic directories. There are only four validation lemmas; no significance or model-general quality claim is made.
