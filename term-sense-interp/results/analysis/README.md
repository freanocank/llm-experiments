# Which earlier analyses still need a qualification?

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

**Literal matches.** The revised count for 1,653 outputs of 1.5B Base is 650 everyday matches, 249 game matches, 690 needing review and 64 with no Chinese. A synonym can land in the review group. The [recheck](../repair_20260917/dsh002/evidence/claim_recheck.json) preserves these counts.

**A mean divided twice.** The analysis of 79 shared terms divided an already averaged value by two. The corrected mean was 3.7818, up from 1.8909. The corresponding ratio fell from 1.3414 to 0.6707. Check the [recalculation](../../docs/附件/04_复算平均数.stdout.txt).

**Glossary conditions.** Conditions 6 and 7 differ in wording, length and information. Condition 7 leaves out the full candidate but may retain its first token. The difference therefore cannot measure how much the model copied. Read the correction at the top of [the original comparison](cond7_final.md).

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
