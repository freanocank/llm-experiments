# Available scripts

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Data preparation, SFT, A/B and DeepSeek validation generation, COMET scoring and paired metric reports are implemented. GRPO remains pending.

- [preflight.py](preflight.py) — Offline hardware/model-file/package inventory
- [build_synthetic_dataset.py](build_synthetic_dataset.py) — Deterministic export of authored data; refuses an existing output directory
- [audit_synthetic_dataset.py](audit_synthetic_dataset.py) — Data schema-adjacent, leakage, formatting, term and hash checks
- [inspect_paratranz_archive.py](inspect_paratranz_archive.py) — Offline ZIP/localization inventory; no extraction, bilingual import or model calls
- [align_ek2_localization.py](align_ek2_localization.py) — Local source/target alignment and candidate triage; no final splits or model calls

- [corpus_rules.py](corpus_rules.py) — Batch labels, structural screening, script relationship and similarity grouping
- [prepare_real_corpus.py](prepare_real_corpus.py) — Preserve real pairs, tokenize locally, split by group and export; refuses existing output
- [audit_real_corpus.py](audit_real_corpus.py) — Verify integrity and export contracts; optionally seal a new pending package
- [test_corpus_rules.py](test_corpus_rules.py) — Eight model-free rule and grouping tests


- [run_ek2_sft.py](run_ek2_sft.py) — Offline text-only LoRA training with the installed MLX-VLM loader/modules; real train and valid only
- [sft_support.py](sft_support.py) — Exact token serialization, frozen code/environment, per-run events and artifact hashes
- [report_sft_run.py](report_sft_run.py) — Recheck a completed SFT run and create loss curves and article statistics without loading a model

- [plot_sft_resources.py](plot_sft_resources.py) — Per-step loss, gradient, timing, token and Metal memory charts
- [run_valid_comparison.py](run_valid_comparison.py) — Frozen 200-row original/SFT preview and prespecified 100-row review sample
- [prepare_comet.py](prepare_comet.py) — Download and verify pinned COMET plus encoder configuration/tokenizer
- [score_valid_comet.py](score_valid_comet.py) — Offline technical checks and full original/SFT/DeepSeek validation COMET scoring
- [run_deepseek_valid.py](run_deepseek_valid.py) — Official DeepSeek Flash API with matching prompts and local-only credential
- [analyze_valid_comparison.py](analyze_valid_comparison.py) — Full-corpus BLEU, chrF, COMET and paired group bootstrap
- [render_valid_comparison.py](render_valid_comparison.py) — Local three-system case browser, selected examples and metric figures

[Parent](../README.md)

- [build_experiment_workbook.mjs](build_experiment_workbook.mjs) — Native editable workbook using the bundled Artifact Tool.
- [update_sft_epoch_workbook.mjs](update_sft_epoch_workbook.mjs) — ID-matched incremental epoch results with reviewer-note preservation and backups.
- [run_sft_epochs.py](run_sft_epochs.py) — Four pure-SFT epochs with exact epoch-1 replay and continuous Adam state.
- [analyze_sft_epochs.py](analyze_sft_epochs.py) — Verify all 200 records after four epochs, compare six systems and compute paired leakage-group intervals.
- [run_ek2_grpo.py](run_ek2_grpo.py) / [grpo_policy.py](grpo_policy.py) — Native MLX GRPO technical runner; full-FP32 gates passed; formal runs in progress.
- [grpo_rewards.py](grpo_rewards.py) / [grpo_reward_worker.py](grpo_reward_worker.py) / [grpo_client.py](grpo_client.py) — Chinese reward definitions and isolated COMET service.
- [check_grpo_probability_paths.py](check_grpo_probability_paths.py) — Likelihood-path diagnosis without updates.

- [run_sft_ablation.py](run_sft_ablation.py) — Matched one-epoch parameter trials with generation and saved Adam states.
- [sample_training_resources.py](sample_training_resources.py) — Bounded read-only concurrency resource sampling.

- [analyze_sft_ablation.py](analyze_sft_ablation.py) — Score completed parameter trials and compute matched group-bootstrap comparisons.
- [update_sft_ablation_workbook.mjs](update_sft_ablation_workbook.mjs) — Append parameter results, preserving existing reviewer notes.

- [grpo_precision.py](grpo_precision.py) — Process-local precision helpers.

- [check_grpo_precision.py](check_grpo_precision.py) — Paired cached/full likelihood diagnosis.

- [grpo_native_eval.py](grpo_native_eval.py) — Historical native-precision evaluation process.

- [check_grpo_native_evaluation.py](check_grpo_native_evaluation.py) — Exact replay check of all 200 historical SFT validation outputs.

- [run_grpo_batch.py](run_grpo_batch.py) — Bounded two-job queue with technical gates and automatic analysis.

- [analyze_grpo.py](analyze_grpo.py) — Complete-branch validation metrics and paired group intervals.

- [update_grpo_workbook.mjs](update_grpo_workbook.mjs) — Append GRPO results and native charts without replacing reviewer notes.

- [prepare_shared_project_assets.py](prepare_shared_project_assets.py) — Freeze candidate terms from SFT train only.

- [analyze_final_comparison.py](analyze_final_comparison.py)
- [check_comet_capacity.py](check_comet_capacity.py)
- [check_grpo_overflow.py](check_grpo_overflow.py)
- [final_eval_support.py](final_eval_support.py)
- [prepare_final_comparison.py](prepare_final_comparison.py)
- [run_final_deepseek.py](run_final_deepseek.py)
- [run_final_local.py](run_final_local.py)
- [run_grpo_batch_v4.py](run_grpo_batch_v4.py)

- [prepare_metricx.py](prepare_metricx.py)

- [check_metricx_coverage.py](check_metricx_coverage.py)

- [check_metricx_runtime.py](check_metricx_runtime.py)

- [analyze_sft_factorial.py](analyze_sft_factorial.py)

- [run_metricx_grpo.py](run_metricx_grpo.py)

- [metricx_reward_worker.py](metricx_reward_worker.py)

- [metricx_rewards.py](metricx_rewards.py)

- [check_metricx_reward.py](check_metricx_reward.py)

- [run_metricx_queue.py](run_metricx_queue.py)

- [analyze_metricx_grpo.py](analyze_metricx_grpo.py)

- [score_reserve_qe.py](score_reserve_qe.py)

- [prepare_expanded_sft.py](prepare_expanded_sft.py)

- [run_expanded_sft.py](run_expanded_sft.py)

- [analyze_expanded_sft.py](analyze_expanded_sft.py)

- [run_sft_expansion_queue.py](run_sft_expansion_queue.py)

- [plot_metricx_progress.py](plot_metricx_progress.py)

- [score_metricx_checkpoint.py](score_metricx_checkpoint.py)

- [update_metricx_preview_workbook.mjs](update_metricx_preview_workbook.mjs)

- [plot_expanded_sft_progress.py](plot_expanded_sft_progress.py)

- [analyze_expanded_sft_matched_control.py](analyze_expanded_sft_matched_control.py)

- [append_metricx_c750_workbook.mjs](append_metricx_c750_workbook.mjs)

- [append_cfinal_expanded_workbook.mjs](append_cfinal_expanded_workbook.mjs)
