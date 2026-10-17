# Residual-norm intervention: three completed extensions

English | [中文](README_ZH.md)

2026-10-17. All three batches completed and passed their numerical/design audits. **The fixed 7B conditions changed few validation answers; sentence translation showed both wording changes and semantic errors; the effect of restoring norm or direction depended on the restoration site.** No consistent translation-quality gain or general norm/confidence versus direction/meaning separation was established.

## Scope

The same 60 synthetic sentences are reused: 36 originally exploratory and 24 originally validation cases. All are now exposed; these are historical group labels, not a fresh independent test. Layer indices start at zero. **L7 × 0.5 and L3 × 2** were selected in the earlier 1.5B exploration and frozen before these runs. No new layer/scale selection used extension outcomes.

| Batch | Completed design records | Independent numerical/design checks |
|---|---:|---:|
| [7B fixed-condition replication](../../runs/2026-10-17_7b_fixed_transfer_01/README.md) | 276: 60 baselines + 120 target interventions + 96 position controls | 5,468 PASS |
| [1.5B sentence translation](../../runs/2026-10-17_sentence_transfer_01/README.md) | 276: the same condition matrix | 3,044 PASS |
| [1.5B norm/direction restoration](../../runs/2026-10-17_geometry_restoration_01/README.md) | 1,068: 60 baselines + 960 local-restoration conditions + 48 final-readout controls | 24,020 PASS |

The 1,620 records are condition observations on 60 sentences, not independent samples. **7B did not run a full layer × scale grid**; earlier failed attempts remain archived. The sentence task uses a new unmarked whole-sentence prompt, realigned source tokens and at most 96 greedy new tokens. Word-only candidates are not scored as sentence prefixes.

Before intervention, 32/36 exploratory 7B baselines passed the frozen Chinese short-answer form proxy; both 1.5B extension batches passed 36/36. All 60 cases remain included. Form qualification does not select semantically correct answers.

## Fixed 7B conditions

| Target intervention | Changed exploratory outputs | Changed historical validation outputs |
|---|---:|---:|
| L7 × 0.5 | 5/36 | 1/24 |
| L3 × 2 | 6/36 | 1/24 |

The two validation changes were “棕榈→棕榈树” (`palm_tree_02`) and “手掌→掌心” (`palm_hand_01`), within the same senses. The earlier 1.5B conditions changed 8/24 and 7/24 answers. This describes these fixed settings; it does not establish greater 7B robustness across layers or tasks. Baselines are not gold translations: the exploratory animal change “海狮→海豹” is not a stamp-to-animal sense repair.

Mean validation changes in total candidate-log-probability margins were −1.1602 and −0.5714; per-token-mean margins changed by −0.8547 and −0.4724. The two preset candidate expressions are neither calibrated sense probabilities nor an accuracy metric.

![7B comparison](../../runs/2026-10-17_7b_fixed_transfer_01/analysis_v1/comparison.png)

## Sentence translation

| Target intervention | Changed exploratory outputs | Changed historical validation outputs | Validation mean first-token KL |
|---|---:|---:|---:|
| L7 × 0.5 | 14/36 | 14/24 | 0.009943 |
| L3 × 2 | 14/36 | 11/24 | 0.014278 |

Any decoded-text difference counts as a change. Longer answers offer more opportunities to differ, and the task/prompt changed; higher counts alone do not establish greater fragility. First-token KL measures next-token distribution displacement, not translation quality.

Selected examples illustrate the distinction, without estimating quality frequencies. “把现金存入了银行→把钱存进了银行” is wording; “决赛赛→决赛” removes a repeated character. For “At the building site, the concrete slab hung from a crane.”, L7 × 0.5 changed the mechanical object from “吊车” to “吊篮”. For the explicitly sweet brown date fruit, L3 × 2 changed “枣” to “苹果”. The coconut/palm baseline already used the incorrect classifier “一棵椰子”; shrinking produced “椰子树在棕榈树的顶部长出”, introducing a tree/fruit relation error. The baseline is not a correctness standard.

![Sentence comparison](../../runs/2026-10-17_sentence_transfer_01/analysis_v1/comparison.png)

## Restoration depends on position

After scaling a source vector at a block input, one block-output vector is restored once during prefill. For clean vector `c` and perturbed vector `z`, norm restoration is `||c||·z/||z||`, direction restoration is `||z||·c/||c||`, full restoration is `c`, and no restoration retains `z`. Only one vector is replaced; neither the whole model state nor all KV history is restored.

At the **source position after the scaled block**, all 60 cases give:

| Initial scale | Restoration | Mean first-token KL | Changed text |
|---|---|---:|---:|
| L7 × 0.5 | None | 0.153441 | 12/60 |
| L7 × 0.5 | Norm | 0.052625 | 8/60 |
| L7 × 0.5 | Direction | 0.081502 | 11/60 |
| L7 × 0.5 | Full | 1.09×10⁻¹¹ | 0/60 |
| L3 × 2 | None | 0.343652 | 13/60 |
| L3 × 2 | Norm | 0.007789 | 4/60 |
| L3 × 2 | Direction | 0.265997 | 12/60 |
| L3 × 2 | Full | 8.92×10⁻¹² | 0/60 |

Norm-only KL was lower than direction-only KL in 37/60 shrinking cases and 58/60 enlarging cases. This paired count is not a universal rule. Full source restoration gave median maximum first-logit errors of about 4.6–4.9×10⁻⁵, close to the clean baseline but not bitwise identical.

At the **prompt-final readout position after block 15**, even full restoration only reduced mean KL from 0.153441 to 0.149836 or from 0.343652 to 0.336027. One intermediate readout vector did not undo most of the displacement. Later layers rereading the perturbed source is a compatible explanation, not a proven unique path or identified attention circuit.

At the **final readout after block 27**, the six-case architectural control gave KL around 10⁻¹³ with direction restoration and exactly clean first logits with full restoration. Norm restoration barely affected KL. This is consistent with final RMSNorm's approximate scale invariance, not evidence that direction alone carries semantics throughout the model. Only the current first-token readout was restored; later conditional scores and KV history need not recover.

![Restoration comparison](../../runs/2026-10-17_geometry_restoration_01/analysis_v1/comparison.png)

Returning to baseline is not correcting a translation. In the date-fruit word task, clean `date_fruit_01` incorrectly generated “葡萄”. L3 × 2 generated “日期”; norm or full restoration returned to the still-wrong “葡萄”. Under L7 × 0.5, norm restoration generated the English string ` dates`. These counterexamples remain alongside the average KL improvement.

## Numerical evidence and conclusion boundary

Large weights retained original BF16 storage and were cast to FP32 for each linear operation; activations and computation used FP32, without quantization or training updates. **1.5B** ordinary FP32 versus streamed FP32 loading matched full records and first-logit arrays exactly for three cases × three conditions. **7B** did not have a direct full-resident conventional-loader comparison. It separately passed the frozen numerical and cached/full-recomputation gates: maximum first-logit error 9.37×10⁻⁵ and candidate log-probability error 3.32×10⁻⁵, with the original 0.25 threshold unchanged.

The [fresh clean-donor replay](../../diagnostics/2026-10-17_restoration_donor_replay_01/README.md) completed 60 prefills, generated zero tokens and passed 5,917 checks. Every saved clean donor matched its fresh replay; clean first logits matched both restoration baselines and the earlier primary 1.5B baselines. The [supplementary audit](supplementary-validation.json) passed 7,247 metadata/numerical checks, including token sequences, cache argmax, binary array parity and post-run weight/configuration identities for both models. No new weight downloads, paid API calls or training occurred.

Supported: scaling one residual vector can affect downstream computation and some outputs; reversal depends on the restoration site; norm restoration was closer on average at these source sites, while final-readout direction restoration behaved as expected from normalization. A general quality gain, universal model law or complete causal path is not established. Independent human blind review was not performed; it limits claims and is not a prerequisite for a descriptive article about these completed extensions.

## Direct files and reproducibility

| File | Contents |
|---|---|
| [summarize.py](summarize.py) | Rebuild descriptive summaries and fixed selected cases from the three raw batches; no model execution |
| [descriptive-summary.json](descriptive-summary.json) | Source hashes, 1,620-record summaries and paired counts |
| [selected-case-review.csv](selected-case-review.csv) | 29 post hoc selected records with nonblind Agent notes in Chinese; blank human ratings; not a frequency estimate |
| [audit_supplement.py](audit_supplement.py) | Supplementary metadata/numerical checks and optional local model-file hashing |
| [supplementary-validation.json](supplementary-validation.json) | Actual supplementary-check receipt |
| [donor-manifest-finalization.json](donor-manifest-finalization.json) | Controller sealing of the final closed donor log |

Each batch's `analysis_v1` retains complete output-review exports, condition tables and PNG/SVG figures. All 53 changed sentence-target outputs and 15 changed 7B outputs were read by the Agent, not independently human-reviewed; human columns remain blank. Full logits and restoration vectors are local-only, identified in the [attachment index](../../../.project/artifacts/local-artifacts.json), and absent from ordinary GitHub clones.
