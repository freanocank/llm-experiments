# 哪些旧数字最容易读错？

[English](README.md) | 中文 · [返回上一级](../README_ZH.md)

<!-- directory-readme: v1 -->

**字面命中。** 1.5B 基础模型的 1,653 条回答重新计数后，650 条命中日常候选，249 条命中游戏候选，690 条需要复核，64 条没有中文。同义译法也可能落在待复核组。[核算记录](../repair_20260917/dsh002/evidence/claim_recheck.json)保留了各项数字。

**平均数多除了一次。** 79 个共有词的分析已经求过均值，程序却又除以 2。纠正后，合并均值从 1.8909 变成 3.7818，相应的波动比从 1.3414 降至 0.6707。可对照[复算输出](../../docs/附件/04_复算平均数.stdout.txt)。

**术语解释的写法。** 与条件 6 相比，条件 7 删去了完整候选，仍可能保留译法开头的词元。条件 7 还改了措辞、长度和信息量，所以分数差反映的是两版解释的综合影响。[旧报告开头的更正](cond7_final.md)说明了为什么原先估计的照抄比例不可靠。

### 自由生成回答与运行信息

[freegen_completion-14bi-missing1353-v1.jsonl](freegen_completion-14bi-missing1353-v1.jsonl) · [freegen_completion-14bi-missing1353-v1.run.json](freegen_completion-14bi-missing1353-v1.run.json) · [freegen_completion-14bi-smoke-v1.jsonl](freegen_completion-14bi-smoke-v1.jsonl) · [freegen_completion-14bi-smoke-v1.run.json](freegen_completion-14bi-smoke-v1.run.json) · [freegen_freegen-05b.jsonl](freegen_freegen-05b.jsonl) · [freegen_freegen-05bi.jsonl](freegen_freegen-05bi.jsonl) · [freegen_freegen-14b.jsonl](freegen_freegen-14b.jsonl) · [freegen_freegen-14bi.jsonl](freegen_freegen-14bi.jsonl) · [freegen_freegen-15b.jsonl](freegen_freegen-15b.jsonl) · [freegen_freegen-15bi.jsonl](freegen_freegen-15bi.jsonl)

### 均值与波动

[item_variance_audit.md](item_variance_audit.md) · [itemvar_itemvar-15b.jsonl](itemvar_itemvar-15b.jsonl)

### 不同解释写法的对照

[cond7_14b.json](cond7_14b.json) · [cond7_14bi.json](cond7_14bi.json) · [cond7_15b.json](cond7_15b.json) · [cond7_15bi.json](cond7_15bi.json) · [cond7_7b.json](cond7_7b.json) · [cond7_7bi.json](cond7_7bi.json) · [cond7_final.md](cond7_final.md)

### 覆盖情况和未命中项

[coverage_miss_exp219.tsv](coverage_miss_exp219.tsv) · [coverage_miss_exp224.tsv](coverage_miss_exp224.tsv) · [miss_507_audit.md](miss_507_audit.md) · [miss_audit_exp224.tsv](miss_audit_exp224.tsv) · [tokenizer_health.json](tokenizer_health.json)

### 此文件标有起始词元问题，单独留查

[wordlevel_xfam-yi15-9b.BOSBUG.jsonl](wordlevel_xfam-yi15-9b.BOSBUG.jsonl)

### 完整候选的比较

[wordlevel_2scale.tsv](wordlevel_2scale.tsv) · [wordlevel_3scale.txt](wordlevel_3scale.txt) · [wordlevel_exp224-14b.jsonl](wordlevel_exp224-14b.jsonl) · [wordlevel_exp224-7b.jsonl](wordlevel_exp224-7b.jsonl) · [wordlevel_exp224.jsonl](wordlevel_exp224.jsonl) · [wordlevel_xfam-llama32-1b.jsonl](wordlevel_xfam-llama32-1b.jsonl) · [wordlevel_xfam-yi15-9b.jsonl](wordlevel_xfam-yi15-9b.jsonl) · [wordlevel_xfam.txt](wordlevel_xfam.txt)

### 分类、不同模型和统计表

[by_type_exp166-7b.json](by_type_exp166-7b.json) · [by_type_exp166.json](by_type_exp166.json) · [by_type_exp219.json](by_type_exp219.json) · [by_type_exp224.json](by_type_exp224.json) · [ms_7b_vs_instruct.txt](ms_7b_vs_instruct.txt) · [multiscale_4.txt](multiscale_4.txt) · [repr_behav_qwen2.5-1.5b-v4.csv](repr_behav_qwen2.5-1.5b-v4.csv) · [repr_behav_qwen2.5-1.5b-v4_summary.json](repr_behav_qwen2.5-1.5b-v4_summary.json) · [repr_behav_qwen2.5-7b.csv](repr_behav_qwen2.5-7b.csv) · [repr_behav_qwen2.5-7b_summary.json](repr_behav_qwen2.5-7b_summary.json) · [stats_4scale.txt](stats_4scale.txt) · [stats_instruct.txt](stats_instruct.txt)
