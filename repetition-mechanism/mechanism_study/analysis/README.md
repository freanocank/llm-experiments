# Tracing a prediction to an intervention

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

For 制作, start with predictions after the fixed answer, then look up state transfers by format and block. The original outputs may contain different translations, which also affect the next prediction.

## After the same word, how likely is the model to stop?

Fix the opening of the Instruct answer, then add the two end-token probabilities. Each percentage is a prediction at one position. It is not a success rate across repeated translations.

| Answer so far | Format | No examples | One example | Eight examples |
|---|---|---:|---:|---:|
| 制作 | Plain | 0.1917% | 0.0316% | 0.0871% |
| 制作 | Chat | 99.9979% | 99.9992% | 99.9987% |
| 支持 | Plain | 0.0749% | 0.1146% | 0.0944% |
| 支持 | Chat | 75.5165% | 84.4448% | 42.1059% |

Two *support* answers originally began differently. Chat with one example produced 辅助 and plain text with eight produced 辅助位. Fixing 支持 asks what would follow that particular opening. Even below 50% in the last cell, one end token can still outrank every individual alternative.

## Would any state transfer make the model stop?

For *craft* with eight examples, transferring the chat state after block 25 into plain text raised the probability of ending next from 0.0871% to 99.2854%. Compare three controls.

| Operation | Probability of ending next | Actual next step |
|---|---:|---|
| Transfer its own state | 0.0871% | Newline |
| Transfer a state from another condition that continued | 0.0371% | Newline |
| Move the same distance in three random directions | 0.1836%–0.3780% | All three continued |

Chat originally ended with `<|im_end|>`. Plain text after the transfer ended with `<|endoftext|>`. Both counted as stops. In reverse, the chat answer added just two lines before stopping. For *support* the reverse transfer at the same site only added 位. The [recorded continuations](../runs/instruct/patches.jsonl) preserve those differences.

## Is another cycle easier after more repetitions?

Keep the text before the loop fixed, then append 1, 2, 4 or 8 copies of the repeated block. Each cell is the arithmetic mean of the probabilities assigned to individual target tokens in the next cycle. Examples are demonstrations in the prompt. Copies are subsequent repeats.

| Model | Word | Examples | 1 copy | 2 copies | 4 copies | 8 copies |
|---|---|---:|---:|---:|---:|---:|
| Base | craft | 0 | 98.70% | 80.96% | 93.73% | 97.36% |
| Base | craft | 1 | 96.41% | 80.52% | 87.10% | 98.40% |
| Base | support | 8 | 94.33% | 87.51% | 96.30% | 96.95% |
| Instruct | craft | 0 | 93.09% | 98.77% | 99.60% | 99.70% |
| Instruct | craft | 1 | 99.99% | 91.20% | 94.55% | 97.64% |
| Instruct | craft | 8 | 98.29% | 95.66% | 99.66% | 99.83% |
| Instruct | support | 0 | 94.15% | 99.54% | 99.85% | 99.90% |

Five of seven rows fell from one copy to two. For the three Instruct *craft* loops, we also transferred states between histories of one and eight copies. Two directions and four positions gave 24 transfers. None left the old pattern within 48 tokens. Both sides had already seen the loop. A [separate test](../attention_history/runs/README.md) blocked access to repeated history.

**Computation can affect the outcome.** Generating one token at a time reuses previous computations. Reading the whole prefix recomputes them. Of 26 identical prefixes, one gave different next tokens. For Base with *craft*, one example and four copies, incremental generation chose a newline and recomputation chose an end token. Without a higher-precision comparison, the cause remains uncertain.

## Source files

**Compare layer predictions for original and fixed answers**

[natural_readouts.csv](natural_readouts.csv) · [fixed_answer_readouts.csv](fixed_answer_readouts.csv)

**Compare internal states and check what changed after a transfer**

[activation_differences.csv](activation_differences.csv) · [patch_results.csv](patch_results.csv)

**Compare histories, next-cycle token probabilities and internal states**

[loop_history_results.csv](loop_history_results.csv) · [loop_probability_increases.csv](loop_probability_increases.csv) · [loop_activation_differences.csv](loop_activation_differences.csv)

**Check incremental decoding against processing the whole prefix at once**

[cached_vs_prefill.csv](cached_vs_prefill.csv) · [cached_vs_prefill.json](cached_vs_prefill.json)

**Look up summary statistics**

[derived_results.json](derived_results.json)

[Back to the parent guide](../README.md)
