# Which word did the model choose once the target was marked?

[English](README.md) | [中文](README_ZH.md) · [All seven runs](../README.md)

<!-- directory-readme: v1 -->

With brackets around the target word, Qwen2.5-1.5B-Instruct gave a short Chinese answer for all 60 sentences. In the sentence about a sweet brown fruit it translated *date* as 葡萄 (*grape*). Doubling the vector for *date* at layer 3 changed the answer to 日期 (*calendar date*). Both answers fit the requested format.

We selected two settings on 36 sentences and tested 24 others containing *mouse*, *palm*, *date* and *club*. **8/24** responses changed at layer 7 × 0.5 and **7/24** at layer 3 × 2. The original answers matched the reference list 17 times. That rose to 20 after halving the vector and fell to 15 after doubling it. A valid synonym can be missing from the list. We have no independent human ratings for this comparison.

[Translations](analysis_v2/all-output-review.csv) · [Four examples](analysis_v2/INTERPRETATION.md) · [Results and plots](analysis_v2/README.md) · [Earlier figures](analysis_v1/README.md)

## How to check the counts

- See the [protocol](frozen/protocol.json), [examples and positions](frozen/cases.jsonl) and [prompt decisions](frozen/prompt-development-decision.json). The [format check](taskability.json) kept every sentence.
- The [selection record](selection.json) identifies the settings. The 1,782 [raw records](https://raw.githubusercontent.com/freanocank/llm-experiments/refs/heads/main/translation_norm_intervention/runs/2026-10-17_radial_marked_cpu_fp32_03/results.jsonl) ([file page](results.jsonl)) include 252 entries that reuse an earlier answer from the unmodified model. There were 5,243 forward passes using [CPU FP32](runtime.json).
- [19,609 independent checks](independent-validation-v1.json) cover design and arithmetic. Follow [one bank example](../../diagnostics/2026-10-17_marked_mechanism_vectors_01/README.md) through the layers. The [manifest](run-manifest.json) records file hashes. Version 2 added examples and standardized plot colors without changing the statistics.

[`traces/`](traces/) contains 12 traces of vector scaling at layer 15.
