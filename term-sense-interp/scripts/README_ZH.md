# 沿着一个词查早期实验的程序

[English](README.md) | 中文 · [术语选义](../README_ZH.md) / `scripts/`

<!-- directory-readme: v1 -->

先从[已保存的输入](../data/processed/README_ZH.md)找到 *ace*。查提示怎么拼，读输入生成程序。查在哪个位置读分，读定位与计分程序。查模型实际回答，读自由生成。查换掉一部分内部状态后有什么变化，读替换程序。

文件名前的数字沿用开发顺序。按编号全部运行会触发下载、模型计算，还会执行旧版代码。只想核查已发表的数字，可从[已保存的分析表](../results/completion/interpretability/README_ZH.md)入手。后续各批程序随结果单独保存。

### 选词、组装提示和生成数据

[01_build_dataset.py](01_build_dataset.py) · [prompts.py](prompts.py) · [terms.py](terms.py) · [terms_b.py](terms_b.py) · [terms_c.py](terms_c.py) · [terms_clean.py](terms_clean.py) · [terms_d.py](terms_d.py) · [terms_e.py](terms_e.py) · [terms_sent2.py](terms_sent2.py)

### 定位词元、读取候选分数

[13_tokenizer_health.py](13_tokenizer_health.py) · [_chat_span.py](_chat_span.py) · [_debug_lens.py](_debug_lens.py) · [_evaluation.py](_evaluation.py) · [_lens.py](_lens.py) · [_readout.py](_readout.py) · [_terms_util.py](_terms_util.py)

### 加载模型并提取分层读数

[02_extract.py](02_extract.py) · [02_extract_big.py](02_extract_big.py) · [02_extract_hf.py](02_extract_hf.py) · [02_extract_instruct.py](02_extract_instruct.py) · [02_extract_instruct_big.py](02_extract_instruct_big.py) · [02b_neutral.py](02b_neutral.py)

### 比较各层读数和不同模型

[03_analyze.py](03_analyze.py) · [05_onset_analysis.py](05_onset_analysis.py) · [07_repr_behavior.py](07_repr_behavior.py) · [08_stats.py](08_stats.py) · [14_multiscale.py](14_multiscale.py) · [15_crossfamily.py](15_crossfamily.py)

### 替换内部状态与比较对照

[04_patch.py](04_patch.py) · [04_patch_hf.py](04_patch_hf.py) · [06_patch_analysis.py](06_patch_analysis.py) · [_patch_controls.py](_patch_controls.py)

### 检查词表、覆盖范围和条件变化

[09_validate_corpus.py](09_validate_corpus.py) · [10_group_analysis.py](10_group_analysis.py) · [11_coverage.py](11_coverage.py) · [12_miss_audit.py](12_miss_audit.py) · [19_cond7_analysis.py](19_cond7_analysis.py) · [20_item_variance.py](20_item_variance.py)

### 完整候选计分与自由生成

[16_wordlevel.py](16_wordlevel.py) · [17_wordlevel_summary.py](17_wordlevel_summary.py) · [21_freegen.py](21_freegen.py) · [22_freegen_summary.py](22_freegen_summary.py)

### 演示程序

[RUN_DEMO.py](RUN_DEMO.py) · [demo_layers.py](demo_layers.py)

### 回查修订期间做过的检查

[23_dsh_audit.py](23_dsh_audit.py) · [24_dsh_make_smoke_dataset.py](24_dsh_make_smoke_dataset.py) · [25_dsh_compare_extract.py](25_dsh_compare_extract.py) · [26_dsh_smoke_verify.py](26_dsh_smoke_verify.py) · [27_dsh_make_missing_dataset.py](27_dsh_make_missing_dataset.py) · [28_dsh_verify_claims.py](28_dsh_verify_claims.py) · [29_dsh_verify_round.py](29_dsh_verify_round.py) · [31_dsh_verify_final.py](31_dsh_verify_final.py) · [_run_guard.py](_run_guard.py)

### 下载模型和调度任务

[00_download_models.py](00_download_models.py) · [00_download_models.sh](00_download_models.sh) · [00_download_modelscope.py](00_download_modelscope.py) · [00b_fetch_resume.py](00b_fetch_resume.py) · [18_watch_then_run.sh](18_watch_then_run.sh) · [30_download_alt_families.py](30_download_alt_families.py)

### 旧版内部替换程序

[archive_04_patch_v1.py](archive_04_patch_v1.py)
