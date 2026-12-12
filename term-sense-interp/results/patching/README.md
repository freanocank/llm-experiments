# What changed after an internal state was replaced?

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

Start with the two completion runs. At each layer, compare the same term with the same input. Subtract the original candidate gap (base_margin) from the gap after replacement (margin) to get shift. A positive shift favors the gaming candidate relative to the everyday one. Another word may still win.

The [paired comparison](../completion/interpretability/README.md) explains why matching the size of a change matters. Each row below links the complete file and a term index for its parts. Counting both would duplicate observations.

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
