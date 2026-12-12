# 替换一处内部状态后，候选分数变了多少？

[English](README.md) | 中文 · [返回上一级](../README_ZH.md)

<!-- directory-readme: v1 -->

先看前两行补测。固定输入、术语和层号，用替换后的候选分差 margin 减去原分差 base_margin，得到变化量 shift。正数表示游戏候选相对日常候选上升。模型最终仍可能选第三个词。

[配对结果](../completion/interpretability/README_ZH.md)解释为什么还要控制改动幅度。下表按合并文件计数。想查某个词时，点同一行的分片索引，就能找到对应的原始记录。

| 合并文件 | 不同术语数 | 记录数 | 按词查分片 | 运行记录 |
|---|---:|---:|---|---|
| [completion-15b-patch-v2](completion-15b-patch-v2.jsonl) | 220 | 8,800 | [索引](batches_completion-15b-patch-v2/README_ZH.md) | [记录](completion-15b-patch-v2.run.json) |
| [completion-7b-patch-v2](completion-7b-patch-v2.jsonl) | 220 | 8,800 | [索引](batches_completion-7b-patch-v2/README_ZH.md) | [记录](completion-7b-patch-v2.run.json) |
| [dsh001_smoke_patch](dsh001_smoke_patch.jsonl) | 2 | 30 | [索引](batches_dsh001_smoke_patch/README_ZH.md) | [记录](dsh001_smoke_patch.run.json) |
| [exp166-7b](exp166-7b.jsonl) | 216 | 6,912 | [索引](batches_exp166-7b/README_ZH.md) | — |
| [exp166](exp166.jsonl) | 216 | 6,912 | [索引](batches_exp166/README_ZH.md) | — |
| [exp219-7b](exp219-7b.jsonl) | 221 | 7,072 | [索引](batches_exp219-7b/README_ZH.md) | — |
| [exp219](exp219.jsonl) | 221 | 7,072 | [索引](batches_exp219/README_ZH.md) | — |
| [exp224-7b](exp224-7b.jsonl) | 220 | 7,040 | [索引](batches_exp224-7b/README_ZH.md) | — |
| [exp224](exp224.jsonl) | 220 | 7,040 | [索引](batches_exp224/README_ZH.md) | — |
| [qwen2.5-1.5b](qwen2.5-1.5b.jsonl) | 46 | 1,472 | [索引](batches_qwen2.5-1.5b/README_ZH.md) | — |
| [qwen2.5-7b](qwen2.5-7b.jsonl) | 46 | 1,472 | [索引](batches_qwen2.5-7b/README_ZH.md) | — |

早期文件名和实际词数可能不同。例如 exp166 的文件含 216 个词，exp224 含 220 个。另见[早期汇总](summary.json)和[作废说明](../void/VOID.md)。
