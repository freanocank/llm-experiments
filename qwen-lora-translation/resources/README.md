# Model revisions, project guidance and setup records

English | [中文](README_ZH.md) · [Game translation](../README.md) / `resources/`

<!-- directory-readme: v1 -->

To identify the translation model, compare the [Qwen3.5-4B revision and file hashes](qwen35_4b_metadata_20260921.json) with the [training settings](../configs/grpo_half_lr_seed44_20260927.json). The setup logs show which files were downloaded. The weights and machine-specific `*.local.json` records stay on the original machine.

- The [corpus survey](corpus_research_2026-09-21.json) lists the translation projects we considered. The [alignment report](../reports/alignment-2026-09-21/README.md) shows how we paired English and Chinese passages from Elder Kings 2.
- [Shared project guidance](shared-project-assets-20260922/README.md) explains how 17 terms and three style conventions came from training data.
- The [paper authors’ code snapshot](grpo-author-20260922/source-manifest.json) documents the original method. See [scripts](../scripts/README.md) for this study’s implementation and reward changes.
- To see whether the scoring tools could read a translation all the way to the end, check the [COMET capacity audit](grpo_comet_length_audit_20260922.json) and [MetricX test](../reports/metricx-preflight-20260922/).

## Browse by purpose

<details>
<summary>Scoring environments, download logs and input limits (9)</summary>

- [comet_download_20260922.log](comet_download_20260922.log)
- [eval_environment_install_20260922.log](eval_environment_install_20260922.log)
- [eval_environment_install_20260922_retry02.log](eval_environment_install_20260922_retry02.log)
- [grpo_comet_length_audit_20260922.json](grpo_comet_length_audit_20260922.json)
- [metricx-coverage-20260922.log](metricx-coverage-20260922.log)
- [metricx-runtime-20260922.log](metricx-runtime-20260922.log)
- [metricx-tokenizer-download-20260922.log](metricx-tokenizer-download-20260922.log)
- [metricx-weights-download-20260922.log](metricx-weights-download-20260922.log)
- [metricx-weights-download-http-20260922.log](metricx-weights-download-http-20260922.log)

</details>

<details>
<summary>Early training and verification (11)</summary>

- [delivery_check.json](delivery_check.json)
- [experiment_delivery_20260922.json](experiment_delivery_20260922.json)
- [repository_check_20260922.json](repository_check_20260922.json)
- [run_integrity_20260922.json](run_integrity_20260922.json)
- [scaffold_check.json](scaffold_check.json)
- [sft-factorial-scoring-20260922.log](sft-factorial-scoring-20260922.log)
- [sft-factorial-summary-20260922.log](sft-factorial-summary-20260922.log)
- [sft-factorial-workbook-20260922.log](sft-factorial-workbook-20260922.log)
- [sft-factorial-workbook-format-20260922.log](sft-factorial-workbook-format-20260922.log)
- [validation_analysis_20260922_v2.log](validation_analysis_20260922_v2.log)
- [validation_report_qa_20260922.json](validation_report_qa_20260922.json)

</details>

<details>
<summary>Project materials, model versions and code sources (6)</summary>

- [corpus_research_2026-09-21.json](corpus_research_2026-09-21.json)
- [grpo-author-20260922](grpo-author-20260922/README.md)
- [grpo_author_code_tree_20260922.json](grpo_author_code_tree_20260922.json)
- [qwen35_4b_metadata_20260921.json](qwen35_4b_metadata_20260921.json)
- [remote_metadata.json](remote_metadata.json)
- [shared-project-assets-20260922](shared-project-assets-20260922/README.md)

</details>

[Back to the translation study](../README.md)
