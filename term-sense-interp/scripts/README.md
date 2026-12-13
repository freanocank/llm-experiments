# Follow one term through the early experiments

English | [中文](README_ZH.md) · [Word sense](../README.md) / `scripts/`

<!-- directory-readme: v1 -->

Find *ace* in [the saved inputs](../data/processed/README.md). The prompt builder shows how the model saw the word. The scoring helpers identify the location and the two candidate tokens. The generation and intervention scripts show how the program recorded the original answer and what happened after replacing a vector.

The numbers in the filenames reflect the order in which the scripts were developed. Some download models or run inference, while others preserve earlier methods. To check a published figure from existing records, start with the [saved analysis](../results/completion/interpretability/README.md). Later studies keep code beside the results.

### Build prompts and select terms

[01_build_dataset.py](01_build_dataset.py) · [prompts.py](prompts.py) · [terms.py](terms.py) · [terms_b.py](terms_b.py) · [terms_c.py](terms_c.py) · [terms_clean.py](terms_clean.py) · [terms_d.py](terms_d.py) · [terms_e.py](terms_e.py) · [terms_sent2.py](terms_sent2.py)

### Locate tokens and read scores

[13_tokenizer_health.py](13_tokenizer_health.py) · [_chat_span.py](_chat_span.py) · [_debug_lens.py](_debug_lens.py) · [_evaluation.py](_evaluation.py) · [_lens.py](_lens.py) · [_readout.py](_readout.py) · [_terms_util.py](_terms_util.py)

### Run a model on the prompt

[02_extract.py](02_extract.py) · [02_extract_big.py](02_extract_big.py) · [02_extract_hf.py](02_extract_hf.py) · [02_extract_instruct.py](02_extract_instruct.py) · [02_extract_instruct_big.py](02_extract_instruct_big.py) · [02b_neutral.py](02b_neutral.py)

### Observe and compare layers

[03_analyze.py](03_analyze.py) · [05_onset_analysis.py](05_onset_analysis.py) · [07_repr_behavior.py](07_repr_behavior.py) · [08_stats.py](08_stats.py) · [14_multiscale.py](14_multiscale.py) · [15_crossfamily.py](15_crossfamily.py)

### Intervene and compare controls

[04_patch.py](04_patch.py) · [04_patch_hf.py](04_patch_hf.py) · [06_patch_analysis.py](06_patch_analysis.py) · [_patch_controls.py](_patch_controls.py)

### Check the vocabulary, coverage and conditions

[09_validate_corpus.py](09_validate_corpus.py) · [10_group_analysis.py](10_group_analysis.py) · [11_coverage.py](11_coverage.py) · [12_miss_audit.py](12_miss_audit.py) · [19_cond7_analysis.py](19_cond7_analysis.py) · [20_item_variance.py](20_item_variance.py)

### Score whole candidates and inspect generated answers

[16_wordlevel.py](16_wordlevel.py) · [17_wordlevel_summary.py](17_wordlevel_summary.py) · [21_freegen.py](21_freegen.py) · [22_freegen_summary.py](22_freegen_summary.py)

### Small demonstrations

[RUN_DEMO.py](RUN_DEMO.py) · [demo_layers.py](demo_layers.py)

### Reconstruct the historical repair checks

[23_dsh_audit.py](23_dsh_audit.py) · [24_dsh_make_smoke_dataset.py](24_dsh_make_smoke_dataset.py) · [25_dsh_compare_extract.py](25_dsh_compare_extract.py) · [26_dsh_smoke_verify.py](26_dsh_smoke_verify.py) · [27_dsh_make_missing_dataset.py](27_dsh_make_missing_dataset.py) · [28_dsh_verify_claims.py](28_dsh_verify_claims.py) · [29_dsh_verify_round.py](29_dsh_verify_round.py) · [31_dsh_verify_final.py](31_dsh_verify_final.py) · [_run_guard.py](_run_guard.py)

### Download models and schedule jobs

[00_download_models.py](00_download_models.py) · [00_download_models.sh](00_download_models.sh) · [00_download_modelscope.py](00_download_modelscope.py) · [00b_fetch_resume.py](00b_fetch_resume.py) · [18_watch_then_run.sh](18_watch_then_run.sh) · [30_download_alt_families.py](30_download_alt_families.py)

### Archived intervention code

[archive_04_patch_v1.py](archive_04_patch_v1.py)
