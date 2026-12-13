# Which runs can tell us about translation?

[English](README.md) | [中文](README_ZH.md) · [Residual vectors](../README.md) / `runs/`

<!-- directory-readme: v1 -->

**Doubling one vector at layer 3 changed 7 of 24 single-word answers and 11 of 24 sentence translations.** Both comparisons used the same 1.5B model and the same 24 validation sentences. The other setting halved the vector at layer 7.

Start with the marked-word study to see what happens when we scale a vector. The next three runs reuse those 60 sentences to test a larger model, a longer answer and different ways to undo the change. Each run records the translation for each setting, so a sentence can appear many times.

## Main study and three follow-ups

| Run | What happened |
| --- | --- |
| [1.5B, marked word](2026-10-17_radial_marked_cpu_fp32_03/README.md) | After choosing two settings on 36 sentences, we saw 8 and 7 answers change on the other 24. |
| [7B follow-up](2026-10-17_7b_fixed_transfer_01/README.md) | With 7B, the wording changed in one of the 24 cases at each setting. |
| [1.5B, full sentences](2026-10-17_sentence_transfer_01/README.md) | Full sentences changed in 14/24 and 11/24 cases at the two settings. |
| [1.5B, restoring vectors](2026-10-17_geometry_restoration_01/README.md) | Whether the original answer returned depended on the layer and position where we restored the vector. |

## Why three earlier attempts were set aside

| Run | What happened |
| --- | --- |
| [First 7B attempt](2026-10-17_radial_v1_01/README.md) | Reusing earlier calculations and starting over gave scores that differed by 0.546875. The limit was 0.25. The [failure record](2026-10-17_radial_v1_01/failure.json) supersedes the setup note. |
| [Interrupted 1.5B run](2026-10-17_radial_qwen15b_fp32_01/README.md) | Stopped after 22 records. A new run started from scratch. |
| [1.5B, original prompt](2026-10-17_radial_qwen15b_cpu_fp32_02/README.md) | Before any intervention, 42 of 60 answers contained no Chinese characters. We changed the prompt to mark the word to translate. |

The checks listed inside each run cover the calculations and study design. The translations have no independent blind ratings.

[Diagnostics](../diagnostics/README.md) · [Overview](../README.md)
