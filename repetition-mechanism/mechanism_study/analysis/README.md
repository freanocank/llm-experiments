# analysis — Derived first-round analyses of stopping, loop history and state patching

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Derived first-round analyses of stopping, loop history and state patching.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Files in this directory

- [activation_differences.csv](activation_differences.csv) — Layer-state distances, cosine similarities and norms across example counts. Fields include: `family`, `style`, `term`, `shots_a`, `shots_b`, `block`.

- [cached_vs_prefill.csv](cached_vs_prefill.csv) — Per-case comparison of cached decoding and full-prefix recomputation on identical histories. Fields include: `probe_id`, `record_id`, `copies`, `prefix_tokens`, `cached_next_id`, `cached_next_text`.

- [cached_vs_prefill.json](cached_vs_prefill.json) — Summary and limits of cached-decoding versus full-prefix comparisons. Fields include: `created_utc`, `source`, `identical_history_comparisons`, `next_token_disagreements`, `complete_next_cycles_comparable`, `natural_trace_nonmonotonic_cases`.

- [derived_results.json](derived_results.json) — Derived metrics/results written by analysis code.

- [fixed_answer_readouts.csv](fixed_answer_readouts.csv) — Stopping probabilities and token readouts after a fixed translated answer. Fields include: `record_id`, `family`, `style`, `term`, `shots`, `fixed_answer`.

- [loop_activation_differences.csv](loop_activation_differences.csv) — Layer-state differences across repeated-history lengths. Fields include: `record_id`, `block`, `l2_distance`, `cosine`, `norm_1`, `norm_8`.

- [loop_history_results.csv](loop_history_results.csv) — Probabilities and continuations across loop-history lengths and control conditions. Fields include: `record_id`, `variant`, `term`, `shots`, `copies`, `history_control`.

- [loop_probability_increases.csv](loop_probability_increases.csv) — Fraction of cycle tokens with higher probability after adding history copies. Fields include: `record_id`, `from_copies`, `to_copies`, `fraction_tokens_probability_increased`.

- [natural_readouts.csv](natural_readouts.csv) — First lines, stopping probabilities and highest-scoring tokens at natural generation positions. Fields include: `record_id`, `kind`, `first_line`, `eos_probability`, `top_token`, `top_is_eos`.

- [patch_results.csv](patch_results.csv) — Readouts, generations and stopping results for activation-patching conditions. Fields include: `patch_id`, `pair_id`, `target`, `source`, `block`, `arm`.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

This directory holds derived first-round stopping, loop-history and state-patching analyses used by the figures and REPORT.md. FFN and attention analyses remain in their own batch directories.

[Return to the parent guide](../README.md)
