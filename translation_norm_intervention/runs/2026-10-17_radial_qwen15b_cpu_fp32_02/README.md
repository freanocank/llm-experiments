# Why repeat a run that finished?

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The prompt asked for the “last word.” Before any intervention, **42 of 60 responses contained no Chinese characters**. Only 12/60 matched a listed Chinese form, including 4/24 validation responses. The run tells us little about how scaling changes the choice between Chinese words.

The 1,782 records passed [19,602 design and numerical checks](independent-validation-v1.json). They still help check whether cached computations agree with a fresh calculation. The checks do not grade translations.

- Compare the [outputs](results.jsonl) with the [language review](task-review-v2.json).
- [Version 1](analysis_v1/README.md) contains the initial statistics. [Version 2](analysis_v2/README.md) adds language checks and fixes figure labels while keeping those statistics.
- The [next experiment](../2026-10-17_radial_marked_cpu_fp32_03/README.md) marked the word with brackets and changed the validation words. Both changes could affect the outcome.
