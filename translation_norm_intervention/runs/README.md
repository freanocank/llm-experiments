# Which runs can tell us about translation?

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The four studies below used the same 60 sentences. Each setting adds a record for a sentence. Check counts refer to the calculations and study design. The translations have not had independent blind review.

## Main study and three follow-ups

| Run | What happened |
| --- | --- |
| [1.5B, marked word](2026-10-17_radial_marked_cpu_fp32_03/README.md) | All 60 responses met the short-answer rule. We chose two settings on 36 sentences and tested them on 24 others. |
| [7B follow-up](2026-10-17_7b_fixed_transfer_01/README.md) | With 7B, the wording changed in one of the 24 cases at each setting. |
| [1.5B, full sentences](2026-10-17_sentence_transfer_01/README.md) | Full sentences changed in 14/24 and 11/24 cases at the two settings. |
| [1.5B, restoring vectors](2026-10-17_geometry_restoration_01/README.md) | Whether the original answer returned depended on the layer and position where we restored the vector. |

## Why three earlier attempts were set aside

| Run | What happened |
| --- | --- |
| [First 7B attempt](2026-10-17_radial_v1_01/README.md) | The cached and recomputed results differed by 0.546875, above 0.25. The [failure record](2026-10-17_radial_v1_01/failure.json) supersedes the setup note. |
| [Interrupted 1.5B run](2026-10-17_radial_qwen15b_fp32_01/README.md) | Stopped after 22 records. A new run started from scratch. |
| [1.5B, original prompt](2026-10-17_radial_qwen15b_cpu_fp32_02/README.md) | Computation finished, but 42 of 60 baselines contained no Chinese. This cannot establish Chinese word choice. |

[Diagnostics](../diagnostics/README.md) · [Overview](../README.md)
