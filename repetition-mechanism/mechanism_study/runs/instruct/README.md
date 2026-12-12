# Finding the transfer that made Instruct stop

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

In [patches.jsonl](patches.jsonl), look up `format_craft_8` with the plain-text run as `target`, `block` 25 and `arm` set to `source`. The model ended immediately. Reverse the source and target and it wrote two more lines. See the [results in context](../../analysis/README.md).

## How the 288 tests break down

For the translation itself, we compared plain text with chat for both words and zero with eight examples for *craft*. For loops, we compared histories of one and eight copies in three *craft* cases. Each of these six pairs ran in both directions after four different blocks.

For each of those 48 combinations we tested the transfer, the original state, an alternative state from a related condition and three random directions. That gives 144 tests at translation boundaries and 144 during loops.

- [Starting predictions](observations.jsonl) · [Loop inputs](loop_inputs.jsonl) · [History comparisons](loop_history.jsonl)
- [Unmodified continuations](patch_baselines.jsonl) · [Design for the translation comparisons](patch_design.jsonl) · [All transfers](patches.jsonl)
- [Run settings](run_manifest.json) · [Status](status.json) · [Vector inventory](vector_manifest.json)

[Run records](../README.md)
