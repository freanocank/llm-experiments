# results — Results and evidence for each batch

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Results and evidence for each batch.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Files in this directory

- [baselines.jsonl](baselines.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `kind`, `record_id`, `generated_token_ids`, `gen`, `trace`, `stop_reason`.

- [chat_trials.jsonl](chat_trials.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `heldout`, `selection_id`, `k`, `arm`, `mode`, `seed`.

- [discovery.jsonl](discovery.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `record_id`, `onset`, `cycle`, `pre_window`, `post_window`, `vector_file`.

- [loop_trials.jsonl](loop_trials.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `heldout`, `selection_id`, `k`, `arm`, `mode`, `seed`.

- [qwen7b_instruct_plain__craft__shots0__k1024__selection.json](qwen7b_instruct_plain__craft__shots0__k1024__selection.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `heldout`, `training_records`, `k`, `candidate_definition`, `candidates`, `layer_counts`.

- [qwen7b_instruct_plain__craft__shots0__k128__selection.json](qwen7b_instruct_plain__craft__shots0__k128__selection.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `heldout`, `training_records`, `k`, `candidate_definition`, `candidates`, `layer_counts`.

- [qwen7b_instruct_plain__craft__shots1__k1024__selection.json](qwen7b_instruct_plain__craft__shots1__k1024__selection.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `heldout`, `training_records`, `k`, `candidate_definition`, `candidates`, `layer_counts`.

- [qwen7b_instruct_plain__craft__shots1__k128__selection.json](qwen7b_instruct_plain__craft__shots1__k128__selection.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `heldout`, `training_records`, `k`, `candidate_definition`, `candidates`, `layer_counts`.

- [qwen7b_instruct_plain__craft__shots8__k1024__selection.json](qwen7b_instruct_plain__craft__shots8__k1024__selection.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `heldout`, `training_records`, `k`, `candidate_definition`, `candidates`, `layer_counts`.

- [qwen7b_instruct_plain__craft__shots8__k128__selection.json](qwen7b_instruct_plain__craft__shots8__k128__selection.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `heldout`, `training_records`, `k`, `candidate_definition`, `candidates`, `layer_counts`.

- [run.log](run.log) — Terminal output containing progress or failure evidence.

- [run_manifest.json](run_manifest.json) — Identity/provenance manifest for the run, sources or delivery. Fields include: `created_utc`, `release`, `model_path`, `identity`, `torch`, `transformers`.

- [status.json](status.json) — Progress/status snapshot for its owning batch. Fields include: `status`, `completed_utc`, `elapsed_seconds`, `output_sha256`.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

These files retain data or process records from their own runs. Check filenames together with model, condition and batch identity. Preserve raw inputs/outputs and create a separate directory for a new run.

[Return to the parent guide](../README.md)
