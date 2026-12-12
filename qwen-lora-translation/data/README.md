# From game text to training and evaluation sets

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

We matched Chinese and English entries by file path and key, then grouped related lines by event or story. Two lines can differ by just one variable. Splitting them at random risks putting near-duplicates in training and testing. See [alignment](../reports/alignment-2026-09-21/README.md) and [grouping](../reports/curation-2026-09-22/README.md).

**Why are there different training counts?** The initial split assigned 1,006 items to SFT, 1,003 to GRPO, 200 to validation, 300 to regular testing and 100 to the challenge set. The SFT set later grew to 6,463 and then 6,928 items. The larger sets include earlier examples. Check [Seed44’s training settings](../configs/grpo_half_lr_seed44_20260927.json) to identify the version used.

The checkout includes IDs, selection procedures and some summaries. Original archives and complete bilingual texts remain local. Review status and exact historical source-version matches are unresolved.

- [raw/](raw/README.md) — Origins of each language
- [prepared/](prepared/README.md) — Training versions and unused drafts
- [splits/](splits/README.md) — Initial split membership by ID
- [examples/](examples/README.md) — Three hand-written examples of the data format
- [synthetic/](synthetic/README.md) — Retired 370-item synthetic pilot

[Back to the translation study](../README.md)
