# Residual-norm intervention: descriptive results

English | [中文](README_ZH.md)

Completed on Qwen/Qwen2.5-1.5B-Instruct, unquantized CPU FP32. The original 7B paths failed engineering gates or loading; this is an independently reported smaller-model fallback.

Task-validity limitation: only 15/60 clean baselines satisfy the later short-Chinese-output proxy. The task was not qualified before this run's interventions. Generated word-sense conclusions are unsupported; use the numerical and propagation observations with this limitation.

Sixty synthetic cases / ten lemmas produced 1,782 design records: 60 clean baselines, 54 smoke cells, 12 terminal controls, 1,512 exploratory cells and 144 held-out validation interventions. The 252 alpha=1 exploration rows explicitly reuse their baseline. Smoke cases overlap exploration; they are not six extra independent cases.

Selection used only 36 exploratory sentences and was frozen before all validation generation. Validation contains 24 sentences in four held-out lemmas, with target, function-word and readout controls. Layers are zero based. No training or new model download occurred.

| Layer / alpha | Mean delta total margin | Mean delta mean margin | Text changed / 24 | Accepted-form matches, clean to changed / 24 |
|---|---:|---:|---:|---:|
| 3 / 0.5 | -0.2140 | -0.0806 | 8 | 4 to 8 |
| 3 / 2.0 | -0.2749 | -0.2221 | 5 | 4 to 6 |

Positive total-margin changes favor the canonical accepted candidate under this scoring rule. They do not establish improved generated translation. Unequal candidate lengths make total and per-token mean margins different measurements. Accepted-form counts are automatic substring diagnostics; no independent human semantic review was performed.

Largest held-out target-position score changes (selection of examples is descriptive, after measurement):

| Sample | Layer / alpha | Raw decoded output | Delta total margin |
|---|---:|---|---:|
| coach_bus_03 | 3 / 0.5 | coach | -4.6666 |
| bark_dog_01 | 3 / 0.5 | 吠 | +3.8645 |
| bark_tree_03 | 3 / 0.5 | 树皮 | -3.4036 |
| coach_bus_01 | 3 / 0.5 | coach | -3.2053 |
| coach_bus_01 | 3 / 2.0 | coach | -3.1357 |
| bark_tree_01 | 3 / 0.5 | 树干被厚厚的树皮覆盖。 | -2.1993 |


- [Summary](summary.json) and [independent validation](independent-validation.json).
- [All 1,782 output records with empty human-review columns](all-output-review.csv).
- [Condition statistics](condition-summary.csv) and [held-out lemma statistics](validation-by-lemma.csv).
- [Exploration](figures/exploration.png), [position controls](figures/validation.png), [module trajectories](figures/trajectories.png), [shared-prefix KL](figures/shared-prefix.png).

The full next-token vectors are local attachments indexed by SHA-256; later candidate-token probabilities remain measured raw outputs. The independent validation recomputes first-token probabilities/KL and verifies arithmetic, design coverage, frozen selection and technical checks. It does not repeat model inference or certify semantics. Failed and interrupted batches remain in the run/diagnostic directories. There are only four validation lemmas; no significance or model-general quality claim is made.
