# Resource inventory

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

No weights are stored here. Machine-specific inventories use ignored *.local.json files.

- [remote_metadata.json](remote_metadata.json) — Verified remote file sizes, revisions and metadata-only retrieval notes
- [scaffold_check.json](scaffold_check.json) — Static scaffold checks and pre-existing repository limitation
- [delivery_check.json](delivery_check.json) — Final static validation of preparation files and 370 synthetic pairs
- [corpus_research_2026-09-21.json](corpus_research_2026-09-21.json) — Public ParaTranz project/file statistics, access results and two pinned open-game text candidates
- [qwen35_4b_metadata_20260921.json](qwen35_4b_metadata_20260921.json) — Selected Qwen3.5-4B MLX 4-bit revision, remote file sizes and digests; local verification is recorded separately

Local COMET download, verified Torch reuse and checkpoint inspection receipts are `comet_download_20260922.local.json`, `eval_torch_reuse_20260922.local.json` and `comet_checkpoint_inspection_20260922.local.json`. Installation/download and v2 analysis logs are retained here.

- [experiment_delivery_20260922.json](experiment_delivery_20260922.json) — SFT and development-preview delivery checks.
- [run_integrity_20260922.json](run_integrity_20260922.json) — 121 run artifact hashes and credential isolation checks.
- [validation_report_qa_20260922.json](validation_report_qa_20260922.json) — Figure and browser filtering/sorting checks.
- [repository_check_20260922.json](repository_check_20260922.json) — Only the pre-existing root ZIP layout issue remains; 1,237 local artifacts checked.

[Parent](../README.md)

- [grpo-author-20260922/](grpo-author-20260922/README.md) — Pinned author code/configuration reference, not executed.
- [grpo_author_code_tree_20260922.json](grpo_author_code_tree_20260922.json) — Pinned upstream tree.

- [shared-project-assets-20260922/](shared-project-assets-20260922/README.md) — Frozen train-derived shared conventions.

MetricX download receipts are `metricx_tokenizer_20260922.local.json` and `metricx_weights_20260922.local.json`; the interrupted Xet and resumed HTTP logs are retained. Full-input runtime evidence is in the MetricX preflight report. No mt5 initial model weights or paid API calls were needed.
