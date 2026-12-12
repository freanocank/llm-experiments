# Which runs can tell us about translation?

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Start with the marked-word run. A sentence can produce one record per setting. The check counts refer to software checks on those records.

## Main study and three follow-ups

| Run | What happened |
| --- | --- |
| [1.5B, marked word](2026-10-17_radial_marked_cpu_fp32_03/README.md) | All 60 baseline responses met the format rule. We chose settings on 36 sentences and checked them on 24 others. |
| [7B follow-up](2026-10-17_7b_fixed_transfer_01/README.md) | 276 records and 5,468 checks. Only the two settings previously selected were tested. |
| [1.5B, full sentences](2026-10-17_sentence_transfer_01/README.md) | 276 records and 3,044 checks. We located the source word again in the new prompt and compared full sentences. |
| [1.5B, restoring vectors](2026-10-17_geometry_restoration_01/README.md) | 1,068 records and 24,020 checks. We restored length, direction or the entire vector. |

## Why three earlier attempts were set aside

| Run | What happened |
| --- | --- |
| [First 7B attempt](2026-10-17_radial_v1_01/README.md) | The cached and recomputed results differed by 0.546875, above 0.25. The [failure record](2026-10-17_radial_v1_01/failure.json) supersedes the setup note. |
| [Interrupted 1.5B run](2026-10-17_radial_qwen15b_fp32_01/README.md) | Stopped after 22 records. A new run started from scratch. |
| [1.5B, original prompt](2026-10-17_radial_qwen15b_cpu_fp32_02/README.md) | Computation finished, but 42 of 60 baselines contained no Chinese. This cannot establish Chinese word choice. |

[Diagnostics](../diagnostics/README.md) · [Overview](../README.md)
