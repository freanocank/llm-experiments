# Which word did the model choose once the target was marked?

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

All 60 baseline answers from Qwen2.5-1.5B-Instruct met the short Chinese answer rule. Yet the model called the fruit *date* a grape (葡萄). Would scaling one vector at that word change the response to the same sentence?

We selected two settings on 36 sentences and tested 24 others containing *mouse*, *palm*, *date* and *club*. **8/24** responses changed at layer 7 × 0.5 and **7/24** at layer 3 × 2. Matches against listed forms went from 17 to 20 and 15 respectively. Two synonyms can differ in whether they match. There were no independent human ratings.

[Translations](analysis_v2/all-output-review.csv) · [Four examples](analysis_v2/INTERPRETATION.md) · [Results and plots](analysis_v2/README.md) · [Earlier figures](analysis_v1/README.md)

## How to check the counts

- See the [protocol](frozen/protocol.json), [examples and positions](frozen/cases.jsonl) and [prompt decisions](frozen/prompt-development-decision.json). The [format check](taskability.json) kept every sentence.
- The [selection record](selection.json) identifies the settings. The 1,782 [raw records](results.jsonl) include 252 explicit baseline reuses. There were 5,243 forward passes using [CPU FP32](runtime.json).
- [19,609 independent checks](independent-validation-v1.json) cover design and arithmetic. Follow [one bank example](../../diagnostics/2026-10-17_marked_mechanism_vectors_01/README.md) through the layers. The [manifest](run-manifest.json) records file hashes. Version 2 added examples and standardized plot colors without changing the statistics.
