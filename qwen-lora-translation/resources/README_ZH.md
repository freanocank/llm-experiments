# 资源盘点

[English](README.md) | 中文

<!-- directory-readme: v1 -->

此处不存权重。机器专用盘点使用被 Git 忽略的 *.local.json 文件。

- [remote_metadata.json](remote_metadata.json) — 已核实的远端文件尺寸、版本与元数据读取记录
- [scaffold_check.json](scaffold_check.json) — 静态骨架检查与已有仓库限制
- [delivery_check.json](delivery_check.json) — 完整准备材料及370条数据的最终静态核查
- [corpus_research_2026-09-21.json](corpus_research_2026-09-21.json) — ParaTranz 公开项目／文件统计、访问结果及两个固定版本的开放游戏文本候选
- [qwen35_4b_metadata_20260921.json](qwen35_4b_metadata_20260921.json) — 已选 Qwen3.5-4B MLX 4-bit 的固定版本、远端文件尺寸与哈希；本地验证另记

本轮COMET下载收据、torch本机复制核验和检查点检查分别保存在`comet_download_20260922.local.json`、`eval_torch_reuse_20260922.local.json`、`comet_checkpoint_inspection_20260922.local.json`；均为本机记录。安装／下载／v2分析日志同目录保存。

- [experiment_delivery_20260922.json](experiment_delivery_20260922.json) — 训练与开发对照交付检查。
- [run_integrity_20260922.json](run_integrity_20260922.json) — 121项运行文件哈希及凭据隔离核验。
- [validation_report_qa_20260922.json](validation_report_qa_20260922.json) — 图表和浏览器筛选／排序检查。
- [repository_check_20260922.json](repository_check_20260922.json) — 仓库检查只剩已有根目录ZIP布局项，1,237项附件已核对。

[上一级](../README_ZH.md)

- [grpo-author-20260922/](grpo-author-20260922/README_ZH.md) — 固定作者代码与配置参考快照，不执行。
- [grpo_author_code_tree_20260922.json](grpo_author_code_tree_20260922.json) — 作者仓库commit与文件清单。

- [shared-project-assets-20260922/](shared-project-assets-20260922/README_ZH.md) — 冻结的训练集归纳资料。

MetricX下载收据为 `metricx_tokenizer_20260922.local.json` 和 `metricx_weights_20260922.local.json`，中断的Xet与成功的HTTP续传日志均保留。完整输入评分证据见MetricX预检报告。没有下载mT5初始模型权重，也没有新增付费API调用。
