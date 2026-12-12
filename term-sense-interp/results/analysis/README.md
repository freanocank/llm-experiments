# Three corrections that change how to read the early results

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

**Which answers matched?** The [revised count](../repair_20260917/dsh002/evidence/claim_recheck.json) covers 1,653 responses from the 1.5B base model. Of these, 650 matched the everyday candidate, 249 matched the game candidate, 690 needed review and 64 contained no Chinese. The review group can include valid synonyms.

**Why did the mean double?** For the 79 terms shared by both groups, the original program divided by two after it had already computed the mean. The [recalculation](../../docs/附件/04_复算平均数.stdout.txt) raised the mean from 1.8909 to 3.7818. The ratio of sentence-to-sentence variation to the absolute mean effect fell from 1.3414 to 0.6707.

**How much did the model copy?** Condition 7 removed the full candidate from the explanation used in condition 6. It could still include the first token, and the wording, length and information also changed. The difference measures the combined effect of those edits. The [correction to the original comparison](cond7_final.md) explains why the earlier estimate of copying was unreliable.

### Generated text and run metadata

[freegen_completion-14bi-missing1353-v1.jsonl](freegen_completion-14bi-missing1353-v1.jsonl) · [freegen_completion-14bi-missing1353-v1.run.json](freegen_completion-14bi-missing1353-v1.run.json) · [freegen_completion-14bi-smoke-v1.jsonl](freegen_completion-14bi-smoke-v1.jsonl) · [freegen_completion-14bi-smoke-v1.run.json](freegen_completion-14bi-smoke-v1.run.json) · [freegen_freegen-05b.jsonl](freegen_freegen-05b.jsonl) · [freegen_freegen-05bi.jsonl](freegen_freegen-05bi.jsonl) · [freegen_freegen-14b.jsonl](freegen_freegen-14b.jsonl) · [freegen_freegen-14bi.jsonl](freegen_freegen-14bi.jsonl) · [freegen_freegen-15b.jsonl](freegen_freegen-15b.jsonl) · [freegen_freegen-15bi.jsonl](freegen_freegen-15bi.jsonl)

### Mean and variance

[item_variance_audit.md](item_variance_audit.md) · [itemvar_itemvar-15b.jsonl](itemvar_itemvar-15b.jsonl)

### Glossary comparisons

[cond7_14b.json](cond7_14b.json) · [cond7_14bi.json](cond7_14bi.json) · [cond7_15b.json](cond7_15b.json) · [cond7_15bi.json](cond7_15bi.json) · [cond7_7b.json](cond7_7b.json) · [cond7_7bi.json](cond7_7bi.json) · [cond7_final.md](cond7_final.md)

### Coverage and mismatches

[coverage_miss_exp219.tsv](coverage_miss_exp219.tsv) · [coverage_miss_exp224.tsv](coverage_miss_exp224.tsv) · [miss_507_audit.md](miss_507_audit.md) · [miss_audit_exp224.tsv](miss_audit_exp224.tsv) · [tokenizer_health.json](tokenizer_health.json)

### Keep this earlier tokenizer issue separate

[wordlevel_xfam-yi15-9b.BOSBUG.jsonl](wordlevel_xfam-yi15-9b.BOSBUG.jsonl)

### Whole-candidate comparisons

[wordlevel_2scale.tsv](wordlevel_2scale.tsv) · [wordlevel_3scale.txt](wordlevel_3scale.txt) · [wordlevel_exp224-14b.jsonl](wordlevel_exp224-14b.jsonl) · [wordlevel_exp224-7b.jsonl](wordlevel_exp224-7b.jsonl) · [wordlevel_exp224.jsonl](wordlevel_exp224.jsonl) · [wordlevel_xfam-llama32-1b.jsonl](wordlevel_xfam-llama32-1b.jsonl) · [wordlevel_xfam-yi15-9b.jsonl](wordlevel_xfam-yi15-9b.jsonl) · [wordlevel_xfam.txt](wordlevel_xfam.txt)

### Groups, models and statistics

[by_type_exp166-7b.json](by_type_exp166-7b.json) · [by_type_exp166.json](by_type_exp166.json) · [by_type_exp219.json](by_type_exp219.json) · [by_type_exp224.json](by_type_exp224.json) · [ms_7b_vs_instruct.txt](ms_7b_vs_instruct.txt) · [multiscale_4.txt](multiscale_4.txt) · [repr_behav_qwen2.5-1.5b-v4.csv](repr_behav_qwen2.5-1.5b-v4.csv) · [repr_behav_qwen2.5-1.5b-v4_summary.json](repr_behav_qwen2.5-1.5b-v4_summary.json) · [repr_behav_qwen2.5-7b.csv](repr_behav_qwen2.5-7b.csv) · [repr_behav_qwen2.5-7b_summary.json](repr_behav_qwen2.5-7b_summary.json) · [stats_4scale.txt](stats_4scale.txt) · [stats_instruct.txt](stats_instruct.txt)
