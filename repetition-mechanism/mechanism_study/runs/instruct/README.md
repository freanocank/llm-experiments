# instruct — Raw Instruct-model generations, probes and patching results

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Raw Instruct-model generations, probes and patching results.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Subdirectories

- `vectors/` — Local tensor attachments omitted from normal Git clones.

## Files in this directory

- [loop_history.jsonl](loop_history.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `probe_id`, `record_id`, `term`, `shots`, `variant`, `copies`.

- [loop_inputs.jsonl](loop_inputs.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `key`, `record_id`, `copies`, `history_control`, `prompt_token_ids`, `suffix_token_ids`.

- [observations.jsonl](observations.jsonl) — Per-case observations; actual fields and measurements depend on the owning batch. Fields include: `record_id`, `variant`, `family`, `prompt_style`, `term`, `shots`.

- [patch_baselines.jsonl](patch_baselines.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `pair_id`, `target`, `source`, `next`, `generated_token_ids`, `gen`.

- [patch_design.jsonl](patch_design.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `pair_id`, `target`, `source`, `same_class_donor`, `same_class_rule`.

- [patches.jsonl](patches.jsonl) — Per-case patching/intervention results. Fields include: `patch_id`, `pair_id`, `target`, `source`, `block`, `arm`.

- [run_manifest.json](run_manifest.json) — Identity/provenance manifest for the run, sources or delivery. Fields include: `family`, `created_utc`, `release`, `source_manifest_sha256`, `plan_sha256`, `code_sha256`.

- [status.json](status.json) — Progress/status snapshot for its owning batch. Fields include: `status`, `pid`, `family`, `completed_utc`, `elapsed_seconds`, `output_sha256`.

- [vector_manifest.json](vector_manifest.json) — Identity/provenance manifest for the run, sources or delivery. Fields include: `qwen7b_instruct_plain__support__shots0__prompt_end.pt`, `qwen7b_instruct_plain__support__shots8__prompt_end.pt`, `qwen7b_instruct_plain__support__shots8__fixed_answer.pt`, `qwen7b_instruct_plain__craft__shots0__loop_4.pt`, `qwen7b_instruct_plain__craft__shots1__prompt_end.pt`, `qwen7b_instruct_plain__craft__shots8__loop_1.pt`.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

Read these materials with the owning experiment's plan, sources and report. This README is later-added directory documentation, not a record of rerunning or validating results.

[Return to the parent guide](../README.md)
