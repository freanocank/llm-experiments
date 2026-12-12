# What comes back when we restore the original vector?

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

17 October 2026 · [Project](../../README.md) · [Examples](selected-case-review.csv)

*The sweet brown fruit sold at the market was a date.* We gave Qwen2.5-1.5B-Instruct this sentence twice. First we asked for just the marked word, then for a translation of the whole sentence. In each task we doubled the length of the vector for *date* at layer 3.

| Task | Original translation of the fruit | After doubling the vector | After restoring the original vector |
|---|---|---|---|
| Translate *date* | 葡萄 (*grape*) | 日期 (*calendar date*) | 葡萄 (*grape*) |
| Translate the sentence | 枣 (*date*) | 苹果 (*apple*) | We only tested restoration on single words. |

Restoring the vector brought back the wrong fruit. That distinction matters throughout this study. We can measure how closely the model returns to its original answer even when the original answer is wrong.

## Why 60 sentences produced 1,620 records

Each record represents one sentence under one setting. In the first study we used 36 synthetic sentences to choose two settings, then tested them on another 24. We kept both settings and reused all 60 sentences in the three follow-ups. **L7 × 0.5** means halving the vector at layer 7. **L3 × 2** means doubling it at layer 3. We count layers from zero.

| Follow-up | Records | How they add up | Checks passed |
|---|---:|---|---:|
| [Translate one word with 7B](../../runs/2026-10-17_7b_fixed_transfer_01/README.md) | 276 | 60 original answers, 120 interventions at the target word and 96 at control positions | 5,468 |
| [Translate full sentences with 1.5B](../../runs/2026-10-17_sentence_transfer_01/README.md) | 276 | The same breakdown, with a new prompt | 3,044 |
| [Restore vectors in 1.5B](../../runs/2026-10-17_geometry_restoration_01/README.md) | 1,068 | 60 original answers, 960 tests of where and how to restore a vector and 48 final-layer controls | 24,020 |

We tested 7B at the two chosen settings. The earlier attempts to test more combinations of layers and scales are in the [run history](../../runs/README.md). For sentence translation, we removed the brackets, located the target word again and let the model generate up to 96 tokens, choosing the highest score at each step. We scored the two candidate words only in the single-word task.

The [format check](../../run_extensions.py) required 30 of the first 36 answers to fit the requested format. After trimming spaces and specified punctuation, a word answer had to contain one to eight Chinese characters. A full sentence needed at least four Chinese characters and a natural stop. The 7B model passed on 32 of 36 examples. Both 1.5B runs passed on all 36. We kept all 60 sentences in each run. The answer 葡萄 (*grape*) would meet the word-format rule even though it names the wrong fruit.

## What changed for 7B?

| Target intervention | Changed among the first 36 | Changed among the other 24 |
|---|---:|---:|
| L7 × 0.5 | 5/36 | 1/24 |
| L3 × 2 | 6/36 | 1/24 |

Both validation changes involved *palm*. In `palm_tree_02`, 棕榈 became 棕榈树, a more explicit way to say *palm tree*. In `palm_hand_01`, 手掌 became 掌心, the center of the palm. Both kept the intended sense. On the same 24 sentences the 1.5B model changed eight answers at the first setting and seven at the second. We chose the settings on 1.5B, so the comparison covers just those two settings for 7B.

One of the first 36 examples used *seal* for the animal. The model changed 海狮 (*sea lion*) to 海豹 (*seal*). Both answers name animals, although only the second names the right one. Counting a switch between the senses *official stamp* and *animal* would miss this correction.

We also tracked the score gap between two candidate translations chosen in advance. Adding up the token log probabilities for each candidate gave mean changes in the gap of −1.1602 and −0.5714 on the 24 validation sentences, in table order. Averaging within each candidate gave −0.8547 and −0.4724. These gaps describe the model’s relative preference for those two phrasings.

![7B comparison](../../runs/2026-10-17_7b_fixed_transfer_01/analysis_v1/comparison.png)

## What changed in full sentences?

| Target intervention | Changed among the first 36 | Changed among the other 24 | Validation mean first-token KL |
|---|---:|---:|---:|
| L7 × 0.5 | 14/36 | 14/24 | 0.009943 |
| L3 × 2 | 14/36 | 11/24 | 0.014278 |

The last column measures how much the probability distribution over the **first token** changed. A KL divergence near zero means that the two distributions are similar. The date and apple example shows what this can miss. The sentences start alike, and the fruit appears near the end.

We counted any difference anywhere in the text. Here are five examples from the [selected translations](selected-case-review.csv).

| Example | What changed |
|---|---|
| A bank deposit | 把现金存入了银行 became 把钱存进了银行. Both describe putting money in the bank. |
| A final match | 决赛赛 became 决赛, removing a repeated character. |
| A concrete slab hanging from a crane | Halving the vector at layer 7 changed 吊车 (*crane*) to 吊篮 (*suspended basket*). |
| The sweet brown fruit | Doubling the vector at layer 3 changed 枣 (*date*) to 苹果 (*apple*). |
| A coconut growing on a palm | The original 一棵椰子 used the classifier for a tree. After we halved the vector, 椰子树在棕榈树的顶部长出 described a coconut tree growing on top of a palm. |

Longer answers give the model more places to change a word. We also changed the prompt, so the counts alone cannot explain why more sentences changed.

![Sentence comparison](../../runs/2026-10-17_sentence_transfer_01/analysis_v1/comparison.png)

## Restoration depends on position

We scaled one vector as it entered a layer, then replaced one vector as it left a layer. We did this once while the model was processing the prompt. The other positions and the saved attention history stayed as they were.

**At the target word**, we made the replacement as the vector left the layer where we scaled it. We could restore the length (the norm), the direction or both. The table covers all 60 sentences. The last column counts answers that still differed from the original.

<details>
<summary>How we calculated each replacement</summary>

Let `c` be the original vector and `z` the vector after the intervention. To restore length, use `||c||·z/||z||`. To restore direction, use `||z||·c/||c||`. Full restoration uses `c`. With no restoration, the model keeps `z`.

</details>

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

Restoring length brought the first-token distribution closer to the original than restoring direction did in 37 of 60 cases after halving and 58 of 60 after doubling. Restoring the entire vector brought back the original text every time. Small numerical differences remained. Across sentences, the median of the largest absolute difference in first-token scores was about 4.6–4.9 × 10⁻⁵.

**At the end of the prompt, after layer 15**, restoring the entire vector made little difference. Mean KL fell from 0.153441 to 0.149836 after halving and from 0.343652 to 0.336027 after doubling. Later layers might still draw on the altered source word. This comparison leaves open which attention paths they use.

**At the end of the prompt, after layer 27**, the model is about to compute its first answer token. Its final normalization step (RMSNorm) largely cancels changes in length. In six control cases, restoring length barely changed KL. Restoring direction brought KL down to about 10⁻¹³. Restoring the full vector recovered the exact first-token scores. Later tokens still depend on the saved attention history.

![Restoration comparison](../../runs/2026-10-17_geometry_restoration_01/analysis_v1/comparison.png)

For the fruit in `date_fruit_01`, restoring length alone after doubling the vector brought back 葡萄 (*grape*). Restoring length after halving the vector produced the English text ` dates`, including the initial space. Both examples help explain why we report the actual outputs alongside average KL.

## How we checked the calculations

- **Loading the models.** The sentence and restoration runs used FP32 throughout. To fit 7B in memory we stored large weights in their original BF16 format and converted them to FP32 as each linear operation needed them. All calculations and activations used FP32. We kept the weights fixed and used no additional quantization.
- **Comparing loading methods.** On 1.5B, loading everything as FP32 at the start and converting weights as needed gave identical records and first-token score arrays for three examples under three settings each. We could only run the second method on 7B. Comparing cached calculations with full recomputation on 7B gave maximum errors of 9.37 × 10⁻⁵ for first-token scores and 3.32 × 10⁻⁵ for candidate log probabilities, both below the original 0.25 limit.
- **Verifying replacements.** We [recomputed the original vectors](../../diagnostics/2026-10-17_restoration_donor_replay_01/README.md) for all 60 prompts without generating new text. All 5,917 checks passed. Each vector matched its saved copy. First-token scores matched both the original 1.5B study and the restoration run.
- **Checking the files.** The [supplementary audit](supplementary-validation.json) passed 7,247 checks covering token sequences, top choices from cached scores, stored arrays, model weights and configurations.

## Files and reproducibility

| File | Contents |
|---|---|
| [summarize.py](summarize.py) | Rebuild the summaries and selected examples from the three runs without loading a model |
| [descriptive-summary.json](descriptive-summary.json) | Source hashes, 1,620-record summaries and paired counts |
| [selected-case-review.csv](selected-case-review.csv) | 29 selected examples with notes from an agent that saw the outputs. Human rating columns are blank. |
| [audit_supplement.py](audit_supplement.py) | Check metadata and calculations, with an option to verify local model files |
| [supplementary-validation.json](supplementary-validation.json) | Results of those checks |
| [donor-manifest-finalization.json](donor-manifest-finalization.json) | Why the replay log was checked and sealed again after the process exited |

Each run stores its full tables and figures in `analysis_v1`.

- **Responses examined.** An agent read 53 changed sentence translations from interventions at the target word, plus 15 changed 7B answers. Those 15 include 13 changes at the target word and two at the end of the prompt.
- **Examples in the table.** The 29 examples comprise four 7B cases, nine sentence translations and 16 restorations. They were selected after seeing the results. Estimating the overall error rate would require an independent sample with blind human ratings.

Full vocabulary scores and restoration vectors remain local. See the [attachment index](../../../.project/artifacts/local-artifacts.json).
