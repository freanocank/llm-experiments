# analysis — Summaries of measurements and saved free generations

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Summaries of measurements and saved free generations.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Files in this directory

- [by_type_exp166-7b.json](by_type_exp166-7b.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `narrowing`, `metaphor`, `metonymy`, `loan_shift`, `broadening`.

- [by_type_exp166.json](by_type_exp166.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `narrowing`, `metaphor`, `metonymy`, `loan_shift`, `broadening`.

- [by_type_exp219.json](by_type_exp219.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `narrowing`, `metaphor`, `metonymy`, `loan_shift`, `broadening`.

- [by_type_exp224.json](by_type_exp224.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `narrowing`, `metaphor`, `metonymy`, `loan_shift`, `broadening`.

- [cond7_14b.json](cond7_14b.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `tag`, `main_tag`, `n_subset`, `gains`.

- [cond7_14bi.json](cond7_14bi.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `tag`, `main_tag`, `n_subset`, `gains`.

- [cond7_15b.json](cond7_15b.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `tag`, `main_tag`, `n_subset`, `gains`.

- [cond7_15bi.json](cond7_15bi.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `tag`, `main_tag`, `n_subset`, `gains`.

- [cond7_7b.json](cond7_7b.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `tag`, `main_tag`, `n_subset`, `gains`.

- [cond7_7bi.json](cond7_7bi.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `tag`, `main_tag`, `n_subset`, `gains`.

- [cond7_final.md](cond7_final.md) — Explanatory, analytical or historical document; consult its directory and text.

- [coverage_miss_exp219.tsv](coverage_miss_exp219.tsv) — Tab-separated result table.

- [coverage_miss_exp224.tsv](coverage_miss_exp224.tsv) — Tab-separated result table.

- [freegen_completion-14bi-missing1353-v1.jsonl](freegen_completion-14bi-missing1353-v1.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `condition`, `shift_type`, `cand_everyday`, `cand_gaming`, `gen`.

- `freegen_completion-14bi-missing1353-v1.lock` — Runtime lock, not an experiment result.

- [freegen_completion-14bi-missing1353-v1.run.json](freegen_completion-14bi-missing1353-v1.run.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`.

- [freegen_completion-14bi-smoke-v1.jsonl](freegen_completion-14bi-smoke-v1.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `condition`, `shift_type`, `cand_everyday`, `cand_gaming`, `gen`.

- `freegen_completion-14bi-smoke-v1.lock` — Runtime lock, not an experiment result.

- [freegen_completion-14bi-smoke-v1.run.json](freegen_completion-14bi-smoke-v1.run.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`.

- [freegen_freegen-05b.jsonl](freegen_freegen-05b.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `condition`, `shift_type`, `cand_everyday`, `cand_gaming`, `gen`.

- [freegen_freegen-05bi.jsonl](freegen_freegen-05bi.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `condition`, `shift_type`, `cand_everyday`, `cand_gaming`, `gen`.

- [freegen_freegen-14b.jsonl](freegen_freegen-14b.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `condition`, `shift_type`, `cand_everyday`, `cand_gaming`, `gen`.

- [freegen_freegen-14bi.jsonl](freegen_freegen-14bi.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `condition`, `shift_type`, `cand_everyday`, `cand_gaming`, `gen`.

- `freegen_freegen-14bi.lock` — Runtime lock, not an experiment result.

- [freegen_freegen-15b.jsonl](freegen_freegen-15b.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `condition`, `shift_type`, `cand_everyday`, `cand_gaming`, `gen`.

- [freegen_freegen-15bi.jsonl](freegen_freegen-15bi.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `condition`, `shift_type`, `cand_everyday`, `cand_gaming`, `gen`.

- [item_variance_audit.md](item_variance_audit.md) — Explanatory, analytical or historical document; consult its directory and text.

- [itemvar_itemvar-15b.jsonl](itemvar_itemvar-15b.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `shift_type`, `src`, `condition`, `sentence`, `margin_readout`.

- [miss_507_audit.md](miss_507_audit.md) — Explanatory, analytical or historical document; consult its directory and text.

- [miss_audit_exp224.tsv](miss_audit_exp224.tsv) — Tab-separated result table.

- [ms_7b_vs_instruct.txt](ms_7b_vs_instruct.txt) — Text notes, templates or execution material.

- [multiscale_4.txt](multiscale_4.txt) — Text notes, templates or execution material.

- [repr_behav_qwen2.5-1.5b-v4.csv](repr_behav_qwen2.5-1.5b-v4.csv) — Per-case or aggregate table for the batch; column names are in its first row. Fields include: `term`, `shift_type`, `behav_gap`, `cos_L0`, `l2_L0`, `cos_L1`.

- [repr_behav_qwen2.5-1.5b-v4_summary.json](repr_behav_qwen2.5-1.5b-v4_summary.json) — Summary derived from existing records. Fields include: `tag`, `n`, `best_layer`, `pearson_1mcos`, `spearman_l2`.

- [repr_behav_qwen2.5-7b.csv](repr_behav_qwen2.5-7b.csv) — Per-case or aggregate table for the batch; column names are in its first row. Fields include: `term`, `shift_type`, `behav_gap`, `cos_L0`, `l2_L0`, `cos_L1`.

- [repr_behav_qwen2.5-7b_summary.json](repr_behav_qwen2.5-7b_summary.json) — Summary derived from existing records. Fields include: `tag`, `n`, `best_layer`, `pearson_1mcos`, `spearman_l2`.

- [stats_4scale.txt](stats_4scale.txt) — Text notes, templates or execution material.

- [stats_instruct.txt](stats_instruct.txt) — Text notes, templates or execution material.

- [tokenizer_health.json](tokenizer_health.json) — Structured configuration/support record; field meanings are not guessed from the name.

- [wordlevel_2scale.tsv](wordlevel_2scale.tsv) — Tab-separated result table.

- [wordlevel_3scale.txt](wordlevel_3scale.txt) — Text notes, templates or execution material.

- [wordlevel_exp224-14b.jsonl](wordlevel_exp224-14b.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `condition`, `shift_type`, `prompt_len`, `term_end`, `cand_everyday`.

- [wordlevel_exp224-7b.jsonl](wordlevel_exp224-7b.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `condition`, `shift_type`, `prompt_len`, `term_end`, `cand_everyday`.

- [wordlevel_exp224.jsonl](wordlevel_exp224.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `condition`, `shift_type`, `prompt_len`, `term_end`, `n_tok_everyday`.

- [wordlevel_xfam-llama32-1b.jsonl](wordlevel_xfam-llama32-1b.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `condition`, `shift_type`, `prompt_len`, `term_end`, `cand_everyday`.

- [wordlevel_xfam-yi15-9b.BOSBUG.jsonl](wordlevel_xfam-yi15-9b.BOSBUG.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `condition`, `shift_type`, `prompt_len`, `term_end`, `cand_everyday`.

- [wordlevel_xfam-yi15-9b.jsonl](wordlevel_xfam-yi15-9b.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `condition`, `shift_type`, `prompt_len`, `term_end`, `cand_everyday`.

- [wordlevel_xfam.txt](wordlevel_xfam.txt) — Text notes, templates or execution material.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

Read these materials with the owning experiment's plan, sources and report. This README is later-added directory documentation, not a record of rerunning or validating results.

[Return to the parent guide](../README.md)
