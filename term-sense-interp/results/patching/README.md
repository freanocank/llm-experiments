# What changed after an internal state was replaced?

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

Start with one of the two `completion` runs below. Pick a term and a layer, then compare the rows for different operations on that same input. Each row records the gap between the game and everyday candidates before and after the change.

`shift = margin − base_margin`

A positive `shift` means the game candidate gained ground. It could still be behind the everyday candidate, or a third translation could lead both. The [paired comparison](../completion/interpretability/README.md) shows how to compare changes of similar size.

Each row in the index below gives you two ways to read the same data. Open the combined file to calculate totals or use the term index to find one example in a smaller file.

| Run | Unique terms | Rows | Find a term | Execution record |
|---|---:|---:|---|---|
| [completion-15b-patch-v2](completion-15b-patch-v2.jsonl) | 220 | 8,800 | [Index](batches_completion-15b-patch-v2/README.md) | [Record](completion-15b-patch-v2.run.json) |
| [completion-7b-patch-v2](completion-7b-patch-v2.jsonl) | 220 | 8,800 | [Index](batches_completion-7b-patch-v2/README.md) | [Record](completion-7b-patch-v2.run.json) |
| [dsh001_smoke_patch](dsh001_smoke_patch.jsonl) | 2 | 30 | [Index](batches_dsh001_smoke_patch/README.md) | [Record](dsh001_smoke_patch.run.json) |
| [exp166-7b](exp166-7b.jsonl) | 216 | 6,912 | [Index](batches_exp166-7b/README.md) | — |
| [exp166](exp166.jsonl) | 216 | 6,912 | [Index](batches_exp166/README.md) | — |
| [exp219-7b](exp219-7b.jsonl) | 221 | 7,072 | [Index](batches_exp219-7b/README.md) | — |
| [exp219](exp219.jsonl) | 221 | 7,072 | [Index](batches_exp219/README.md) | — |
| [exp224-7b](exp224-7b.jsonl) | 220 | 7,040 | [Index](batches_exp224-7b/README.md) | — |
| [exp224](exp224.jsonl) | 220 | 7,040 | [Index](batches_exp224/README.md) | — |
| [qwen2.5-1.5b](qwen2.5-1.5b.jsonl) | 46 | 1,472 | [Index](batches_qwen2.5-1.5b/README.md) | — |
| [qwen2.5-7b](qwen2.5-7b.jsonl) | 46 | 1,472 | [Index](batches_qwen2.5-7b/README.md) | — |

Some older names no longer match the number of terms. For exp166 the files contain 216, and for exp224 they contain 220. See the [old summary](summary.json) and [excluded measurements](../void/VOID.md).
