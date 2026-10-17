# scripts — Terminology experiment runners, scoring, analysis, downloads and historical repair tools

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Terminology experiment runners, scoring, analysis, downloads and historical repair tools.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Files in this directory

- [00_download_models.py](00_download_models.py) — Historical model-download entry point.

- [00_download_models.sh](00_download_models.sh) — Historical model-download entry point.

- [00_download_modelscope.py](00_download_modelscope.py) — Historical model-download entry point.

- [00b_fetch_resume.py](00b_fetch_resume.py) — Resumable model downloader with stall detection.

- [01_build_dataset.py](01_build_dataset.py) — Build experiment units from terms and sentences.

- [02_extract.py](02_extract.py) — Run models and extract layer readings or candidate scores.

- [02_extract_big.py](02_extract_big.py) — Run models and extract layer readings or candidate scores.

- [02_extract_hf.py](02_extract_hf.py) — Run models and extract layer readings or candidate scores.

- [02_extract_instruct.py](02_extract_instruct.py) — Run models and extract layer readings or candidate scores.

- [02_extract_instruct_big.py](02_extract_instruct_big.py) — Run models and extract layer readings or candidate scores.

- [02b_neutral.py](02b_neutral.py) — Add neutral-context baseline measurements.

- [03_analyze.py](03_analyze.py) — Summarize early layer-extraction results.

- [04_patch.py](04_patch.py) — Run corrected internal-state patching.

- [04_patch_hf.py](04_patch_hf.py) — Run corrected internal-state patching.

- [05_onset_analysis.py](05_onset_analysis.py) — Recompute candidate scores and sense margins offline.

- [06_patch_analysis.py](06_patch_analysis.py) — Summarize usable patching records and limitations.

- [07_repr_behavior.py](07_repr_behavior.py) — Analyze association between representation differences and behavioral scores.

- [08_stats.py](08_stats.py) — Compute statistics from saved results.

- [09_validate_corpus.py](09_validate_corpus.py) — Check terminology data and contextual sentences.

- [10_group_analysis.py](10_group_analysis.py) — Summarize by semantic-shift category.

- [11_coverage.py](11_coverage.py) — Check translation-candidate coverage.

- [12_miss_audit.py](12_miss_audit.py) — Audit cases missing the proposed candidates.

- [13_tokenizer_health.py](13_tokenizer_health.py) — Check tokenizer behavior and candidate boundaries.

- [14_multiscale.py](14_multiscale.py) — Compare saved readings across model scales.

- [15_crossfamily.py](15_crossfamily.py) — Analyze cross-family replication.

- [16_wordlevel.py](16_wordlevel.py) — Measure full-candidate word scores.

- [17_wordlevel_summary.py](17_wordlevel_summary.py) — Summarize full-candidate scores.

- [18_watch_then_run.sh](18_watch_then_run.sh) — Historical wait-and-run orchestration script.

- [19_cond7_analysis.py](19_cond7_analysis.py) — Analyze explanation conditions without candidate translations.

- [20_item_variance.py](20_item_variance.py) — Measure variation across contexts for the same term.

- [21_freegen.py](21_freegen.py) — Save full free generations and apply conservative text matching.

- [22_freegen_summary.py](22_freegen_summary.py) — Reclassify saved outputs without new inference.

- [23_dsh_audit.py](23_dsh_audit.py) — Historical audit, missing-case preparation or verification; consult module description.

- [24_dsh_make_smoke_dataset.py](24_dsh_make_smoke_dataset.py) — Historical audit, missing-case preparation or verification; consult module description.

- [25_dsh_compare_extract.py](25_dsh_compare_extract.py) — Historical audit, missing-case preparation or verification; consult module description.

- [26_dsh_smoke_verify.py](26_dsh_smoke_verify.py) — Historical audit, missing-case preparation or verification; consult module description.

- [27_dsh_make_missing_dataset.py](27_dsh_make_missing_dataset.py) — Historical audit, missing-case preparation or verification; consult module description.

- [28_dsh_verify_claims.py](28_dsh_verify_claims.py) — Historical audit, missing-case preparation or verification; consult module description.

- [29_dsh_verify_round.py](29_dsh_verify_round.py) — Historical audit, missing-case preparation or verification; consult module description.

- [30_download_alt_families.py](30_download_alt_families.py) — Download alternative model-family candidates.

- [31_dsh_verify_final.py](31_dsh_verify_final.py) — Read-only verification of historical closeout evidence.

- [RUN_DEMO.py](RUN_DEMO.py) — Stepwise teaching demo that may load models and run experiments.

- [_chat_span.py](_chat_span.py) — Locate task-token spans inside chat templates.

- [_debug_lens.py](_debug_lens.py) — Historical model-loading debug script for cached-state and vocabulary-projection shapes.

- [_evaluation.py](_evaluation.py) — Conservative text matching, not semantic accuracy.

- [_lens.py](_lens.py) — Shared projection of internal states into vocabulary readings.

- [_patch_controls.py](_patch_controls.py) — Construct position/displacement-matched patching controls.

- [_readout.py](_readout.py) — Candidate-scoring, token-boundary and model-path utilities.

- [_run_guard.py](_run_guard.py) — Bind input/code identities and guard against invalid resumes.

- [_terms_util.py](_terms_util.py) — Locate terms and morphological variants.

- [archive_04_patch_v1.py](archive_04_patch_v1.py) — Archived first-version patching implementation.

- [demo_layers.py](demo_layers.py) — Demonstrate layer computation/readouts for one input.

- [prompts.py](prompts.py) — Construct shared prompt templates across conditions.

- [terms.py](terms.py) — Batch definitions of terms, candidate translations and contexts.

- [terms_b.py](terms_b.py) — Batch definitions of terms, candidate translations and contexts.

- [terms_c.py](terms_c.py) — Batch definitions of terms, candidate translations and contexts.

- [terms_clean.py](terms_clean.py) — Batch definitions of terms, candidate translations and contexts.

- [terms_d.py](terms_d.py) — Batch definitions of terms, candidate translations and contexts.

- [terms_e.py](terms_e.py) — Batch definitions of terms, candidate translations and contexts.

- [terms_sent2.py](terms_sent2.py) — Batch definitions of terms, candidate translations and contexts.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

`terms*` and `prompts.py` define terms, candidates and prompts. `00*` downloads models; `02*`, `04*` and other runners perform model computation. Analysis and audit scripts use saved records. DSH-named and `archive_` files retain historical roles and do not define the current default pipeline.

[Return to the parent guide](../README.md)
