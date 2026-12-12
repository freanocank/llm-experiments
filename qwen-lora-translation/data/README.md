# From game text to training and evaluation sets

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

We matched Chinese and English entries by file path and key, then grouped related lines by event or story. Two lines can differ by just one variable. Splitting them at random risks putting near-duplicates in training and testing. See [alignment](../reports/alignment-2026-09-21/README.md) and [grouping](../reports/curation-2026-09-22/README.md).

We initially set aside 200 items for validation, 300 for the regular test and 100 for the challenge. Of the remaining training examples, 1,006 went into supervised fine-tuning (SFT) and 1,003 into reinforcement learning (GRPO). The supervised set grew from 1,006 to 6,463 and finally to 6,928 examples. Each version included the earlier examples. [Seed44](../configs/grpo_half_lr_seed44_20260927.json) started from the model trained on all 6,928.

The checkout includes IDs, selection procedures and some summaries. Original archives and complete bilingual texts remain local. The records leave two questions open. Which translations had undergone review, and had any English lines changed since translation?

- [raw/](raw/README.md) — Origins of each language
- [prepared/](prepared/README.md) — Training versions and unused drafts
- [splits/](splits/README.md) — Initial split membership by ID
- [examples/](examples/README.md) — Three hand-written examples of the data format
- [synthetic/](synthetic/README.md) — Retired 370-item synthetic pilot

[Back to the translation study](../README.md)
