# Why change prompts, models and hardware?

[English](README.md) | [中文](README_ZH.md) · [Residual vectors](../README.md) / `diagnostics/`

<!-- directory-readme: v1 -->

The [first 7B run](../runs/2026-10-17_radial_v1_01/failure.json) failed a basic check. If the input and answer so far are identical, the model should give nearly the same next-token scores whether it reuses earlier calculations or starts from scratch. The largest difference was 0.546875, more than twice the 0.25 limit.

## Could we get the two calculations to agree?

We chose one sentence for all six attempts, *She deposited her paycheck at the bank.* Two attempts completed the comparison, one saved only the baseline scores and three stopped while loading the model. MPS lets the model use the Mac’s GPU. FP32, BF16 and FP16 are number formats with different levels of precision.

| Check | Outcome |
| --- | --- |
| [How far apart were the two 7B calculations?](2026-10-17_cache_precision_01/README.md) | Both 7B settings failed the precision check. The largest BF16 error was 0.640625, and FP16 returned an invalid value (NaN). |
| [7B with FP32 on MPS](2026-10-17_cache_precision_fp32_01/README.md) | The process exited with code 139 while loading the model. The log gives no cause. |
| [Moving vocabulary computation to CPU](2026-10-17_cache_precision_fp32_cpu_vocab_01/README.md) | The run stopped during a device transfer. The failure log lists zero scored records, but the results file contains two baseline rows. |
| [7B entirely on CPU in FP32](2026-10-17_cache_precision_cpu_fp32_01/README.md) | Loading stopped with 8.77 GiB of available memory and 16.53 GiB of swap in use. |
| [1.5B under BF16](2026-10-17_cache_precision_qwen15b_bf16_01/README.md) | The largest difference was 0.421875, above the 0.25 limit. |
| [1.5B with FP32 on MPS](2026-10-17_cache_precision_qwen15b_mps_fp32_01/README.md) | Loading stopped with code 139, as it had with 7B. We switched to the CPU. |

## Did the model answer in the requested format?

| Check | Outcome |
| --- | --- |
| [Why add spaces inside brackets?](2026-10-17_prompt_taskability_01/README.md) | Putting brackets right against the word split some targets into several tokens. We needed each target to occupy one position. |
| [Six examples in two prompt languages](2026-10-17_prompt_taskability_02/README.md) | The Chinese prompt elicited six answers in Chinese and the English prompt elicited three. The reference list missed two of the six Chinese answers. |

## What changed inside the model?

| Check | Outcome |
| --- | --- |
| [Tracing bank in the original prompt](2026-10-17_mechanism_vectors_01/README.md) | At layer 15 the normalized attention input had nearly its original length. Adding the attention output to the scaled residual changed its direction. |
| [Tracing the marked word bank](2026-10-17_marked_mechanism_vectors_01/README.md) | Normalization nearly erased the length difference at the attention input. The next layer still saw a change in the attention keys. |
| [Does using less memory change scores?](2026-10-17_loader_equivalence_01/README.md) | On 1.5B, converting weights as needed gave the same first-token scores as converting them all at once in nine comparisons. |
| [Were the right vectors restored?](2026-10-17_restoration_donor_replay_01/README.md) | All 60 recomputed vectors matched the values used for restoration. Only the inputs were processed. No new translations were generated. |

[Model files and versions](upstream-identity-20261017.json) · [Eleven 7B files](upstream-identity-7b-20261017.json) · [Seven runs](../runs/README.md)
