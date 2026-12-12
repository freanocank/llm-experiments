# Why change prompts, models and hardware?

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

[The first 7B attempt](../runs/2026-10-17_radial_v1_01/failure.json) produced two sets of scores on the same input. Reusing earlier calculations and starting from scratch should produce similar values. The difference exceeded 0.25, so we checked which settings could support further work.

## Six numerical checks

MPS uses the Mac GPU. FP32, BF16 and FP16 describe numerical precision. Runs interrupted during loading provide no scores for a model comparison.

| Check | Outcome |
| --- | --- |
| [How far apart were the two 7B calculations?](2026-10-17_cache_precision_01/README.md) | The largest BF16 error was 0.640625. FP16 produced a nonnumeric result (NaN). Both failed the original check. |
| [7B with FP32 on MPS](2026-10-17_cache_precision_fp32_01/README.md) | The process exited with code 139 while loading the model. It produced no scores, and the log does not establish why. |
| [Moving vocabulary computation to CPU](2026-10-17_cache_precision_fp32_cpu_vocab_01/README.md) | The process waited during a device transfer and was stopped. The results file contains no scored rows, so we cannot assess precision. |
| [7B entirely on CPU in FP32](2026-10-17_cache_precision_cpu_fp32_01/README.md) | Loading stopped before scoring. Available memory was 8.77 GiB and swap usage was 16.53 GiB. The next attempt used the planned 1.5B fallback. |
| [1.5B under BF16](2026-10-17_cache_precision_qwen15b_bf16_01/README.md) | The largest error was 0.421875, still above the 0.25 limit. The smaller model also showed a discrepancy. |
| [1.5B with FP32 on MPS](2026-10-17_cache_precision_qwen15b_mps_fp32_01/README.md) | Loading exited with code 139 before producing scores. The cause remains unknown. The next run used CPU. |

## Did the model answer in the requested format?

| Check | Outcome |
| --- | --- |
| [Why add spaces inside brackets?](2026-10-17_prompt_taskability_01/README.md) | Tight brackets removed the leading space and split some words into several tokens. The design required one position, so preparation stopped before inference. |
| [Six examples in two prompt languages](2026-10-17_prompt_taskability_02/README.md) | All six responses to the Chinese prompt were Chinese, but only four matched listed forms. Three English-prompt responses were Chinese. Neither prompt passed the original rule. |

## From one example to 60 checks of the original vectors

| Check | Outcome |
| --- | --- |
| [Tracing bank in the original prompt](2026-10-17_mechanism_vectors_01/README.md) | At layer 15 the normalized attention input had nearly its original length. Adding the attention output to the scaled residual changed its direction. |
| [Tracing the marked word bank](2026-10-17_marked_mechanism_vectors_01/README.md) | The normalized attention input nearly regained its original length. The scaled residual was still added back. In both settings the attention keys differed more at layer 16 than at layer 15. |
| [Does using less memory change scores?](2026-10-17_loader_equivalence_01/README.md) | Three 1.5B examples with three settings each gave nine matching pairs. All records and every first-token score agreed. This direct comparison did not run on 7B. |
| [Were the right vectors restored?](2026-10-17_restoration_donor_replay_01/README.md) | All 60 recomputed vectors matched the values used for restoration. Only the inputs were processed. No new translations were generated. |

[Model files and versions](upstream-identity-20261017.json) · [Eleven 7B files](upstream-identity-7b-20261017.json) · [Seven runs](../runs/README.md)
