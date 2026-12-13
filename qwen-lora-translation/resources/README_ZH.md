# 模型版本、项目用语与安装记录

[English](README.md) | 中文 · [游戏翻译微调](../README_ZH.md) / `resources/`

<!-- directory-readme: v1 -->

核对翻译模型时，先看 [Qwen3.5-4B 的版本和文件指纹](qwen35_4b_metadata_20260921.json)，再与[训练配置](../configs/grpo_half_lr_seed44_20260927.json)比对。这里保留元数据和安装日志，权重、机器专用的 `*.local.json` 下载收据留在本机。

- [语料来源调查](corpus_research_2026-09-21.json)记录中文项目和当时考虑过的其他语料。[实际配对](../reports/alignment-2026-09-21/README_ZH.md)只涉及《上古之王 2》。
- [共享项目资料](shared-project-assets-20260922/README_ZH.md)说明 17 项用语和 3 条风格约定如何从训练集整理出来。
- [论文作者的代码快照](grpo-author-20260922/source-manifest.json)用于核对原方法。项目自己的实现和奖励改动见[脚本说明](../scripts/README_ZH.md)。
- 下载成功只说明文件到位。核查完整译文能否评分，另看 [COMET 长度检查](grpo_comet_length_audit_20260922.json)和 [MetricX 预检](../reports/metricx-preflight-20260922/)。

## 按用途查找

<details>
<summary>评分环境、下载记录和长度检查 (9)</summary>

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
<summary>早期训练和交付检查 (11)</summary>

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
<summary>项目资料、模型版本与代码来源 (6)</summary>

- [corpus_research_2026-09-21.json](corpus_research_2026-09-21.json)
- [grpo-author-20260922](grpo-author-20260922/README_ZH.md)
- [grpo_author_code_tree_20260922.json](grpo_author_code_tree_20260922.json)
- [qwen35_4b_metadata_20260921.json](qwen35_4b_metadata_20260921.json)
- [remote_metadata.json](remote_metadata.json)
- [shared-project-assets-20260922](shared-project-assets-20260922/README_ZH.md)

</details>

[返回项目首页](../README_ZH.md)
