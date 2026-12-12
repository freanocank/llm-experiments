# Which heads were tested on the four loops?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

We generated five sequences of 50 distinct random tokens and repeated each sequence four times. The resulting rankings gave us two lists of heads, the top 8 and the top 24. We used the same lists for all four loops.

In `trials.jsonl`, match `record_id` and `k` to find a particular loop and list size. For the case that changed with eight heads but remained intact with 24, look for `qwen7b_instruct_plain__craft__shots0`.

- **Random sequences and selected heads**  [probe_inputs.json](probe_inputs.json) · [selection_k8.json](selection_k8.json) · [selection_k24.json](selection_k24.json)
- **Trial records and run settings**  [trials.jsonl](trials.jsonl) · [run_manifest.json](run_manifest.json) · [status.json](status.json)

[Attention head experiment](../README.md)
