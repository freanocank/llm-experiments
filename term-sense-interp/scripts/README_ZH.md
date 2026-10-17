# scripts — 术语实验运行、评分、分析、下载及历史修复工具

[English](README.md) | 中文

<!-- directory-readme: v1 -->

术语实验运行、评分、分析、下载及历史修复工具。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 本目录文件

- [00_download_models.py](00_download_models.py) — 下载模型的历史入口。

- [00_download_models.sh](00_download_models.sh) — 下载模型的历史入口。

- [00_download_modelscope.py](00_download_modelscope.py) — 下载模型的历史入口。

- [00b_fetch_resume.py](00b_fetch_resume.py) — 带断点续传与停滞检查的模型下载器。

- [01_build_dataset.py](01_build_dataset.py) — 从术语与例句构造实验数据集。

- [02_extract.py](02_extract.py) — 运行模型并提取逐层读数或候选分数。

- [02_extract_big.py](02_extract_big.py) — 运行模型并提取逐层读数或候选分数。

- [02_extract_hf.py](02_extract_hf.py) — 运行模型并提取逐层读数或候选分数。

- [02_extract_instruct.py](02_extract_instruct.py) — 运行模型并提取逐层读数或候选分数。

- [02_extract_instruct_big.py](02_extract_instruct_big.py) — 运行模型并提取逐层读数或候选分数。

- [02b_neutral.py](02b_neutral.py) — 补充中性语境基线。

- [03_analyze.py](03_analyze.py) — 汇总早期逐层提取结果。

- [04_patch.py](04_patch.py) — 执行修正后的内部状态替换。

- [04_patch_hf.py](04_patch_hf.py) — 执行修正后的内部状态替换。

- [05_onset_analysis.py](05_onset_analysis.py) — 离线复算候选分数及义项差距。

- [06_patch_analysis.py](06_patch_analysis.py) — 汇总可用替换记录与解释限制。

- [07_repr_behavior.py](07_repr_behavior.py) — 比较状态差异与行为读数的关联。

- [08_stats.py](08_stats.py) — 对已有结果计算统计量。

- [09_validate_corpus.py](09_validate_corpus.py) — 检查术语语料与语境句。

- [10_group_analysis.py](10_group_analysis.py) — 按语义变化类型分组汇总。

- [11_coverage.py](11_coverage.py) — 检查候选译词覆盖情况。

- [12_miss_audit.py](12_miss_audit.py) — 审核候选未命中的案例。

- [13_tokenizer_health.py](13_tokenizer_health.py) — 检查分词器与候选词元边界。

- [14_multiscale.py](14_multiscale.py) — 比较不同模型规模的保存读数。

- [15_crossfamily.py](15_crossfamily.py) — 分析跨模型家族复验。

- [16_wordlevel.py](16_wordlevel.py) — 计算完整候选词分数。

- [17_wordlevel_summary.py](17_wordlevel_summary.py) — 汇总完整候选词评分。

- [18_watch_then_run.sh](18_watch_then_run.sh) — 历史串行等待与执行脚本。

- [19_cond7_analysis.py](19_cond7_analysis.py) — 分析不含参考译法的解释条件。

- [20_item_variance.py](20_item_variance.py) — 检查同一词多个语境的变化。

- [21_freegen.py](21_freegen.py) — 保留完整自然生成并做保守文本匹配。

- [22_freegen_summary.py](22_freegen_summary.py) — 重新标注已保存输出，不重新推理。

- [23_dsh_audit.py](23_dsh_audit.py) — 历史审计、缺失项准备及核验工具；见脚本说明。

- [24_dsh_make_smoke_dataset.py](24_dsh_make_smoke_dataset.py) — 历史审计、缺失项准备及核验工具；见脚本说明。

- [25_dsh_compare_extract.py](25_dsh_compare_extract.py) — 历史审计、缺失项准备及核验工具；见脚本说明。

- [26_dsh_smoke_verify.py](26_dsh_smoke_verify.py) — 历史审计、缺失项准备及核验工具；见脚本说明。

- [27_dsh_make_missing_dataset.py](27_dsh_make_missing_dataset.py) — 历史审计、缺失项准备及核验工具；见脚本说明。

- [28_dsh_verify_claims.py](28_dsh_verify_claims.py) — 历史审计、缺失项准备及核验工具；见脚本说明。

- [29_dsh_verify_round.py](29_dsh_verify_round.py) — 历史审计、缺失项准备及核验工具；见脚本说明。

- [30_download_alt_families.py](30_download_alt_families.py) — 下载其他模型家族候选。

- [31_dsh_verify_final.py](31_dsh_verify_final.py) — 只读核对历史收尾证据。

- [RUN_DEMO.py](RUN_DEMO.py) — 逐步教学演示；可能启动模型及实验步骤。

- [_chat_span.py](_chat_span.py) — 定位聊天模板中的任务词元边界。

- [_debug_lens.py](_debug_lens.py) — 加载模型检查缓存状态与词表投射形状的历史调试脚本。

- [_evaluation.py](_evaluation.py) — 保守的文本匹配，不等同语义准确率。

- [_lens.py](_lens.py) — 将内部状态投射到词表读数的共用实现。

- [_patch_controls.py](_patch_controls.py) — 构造位置与位移量匹配的替换对照。

- [_readout.py](_readout.py) — 候选评分、分词边界和模型路径解析工具。

- [_run_guard.py](_run_guard.py) — 绑定输入与代码身份，防止错误续写旧结果。

- [_terms_util.py](_terms_util.py) — 定位术语及其词形变化。

- [archive_04_patch_v1.py](archive_04_patch_v1.py) — 保留的第一版替换实现；历史参考。

- [demo_layers.py](demo_layers.py) — 展示单条输入的逐层计算和读数。

- [prompts.py](prompts.py) — 构造各条件共用的提示模板。

- [terms.py](terms.py) — 术语、候选译法与语境句的各批定义。

- [terms_b.py](terms_b.py) — 术语、候选译法与语境句的各批定义。

- [terms_c.py](terms_c.py) — 术语、候选译法与语境句的各批定义。

- [terms_clean.py](terms_clean.py) — 术语、候选译法与语境句的各批定义。

- [terms_d.py](terms_d.py) — 术语、候选译法与语境句的各批定义。

- [terms_e.py](terms_e.py) — 术语、候选译法与语境句的各批定义。

- [terms_sent2.py](terms_sent2.py) — 术语、候选译法与语境句的各批定义。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

`terms*` 与 `prompts.py` 负责术语、候选和提示词；`00*` 下载模型，`02*` 与 `04*` 等执行模型计算；分析和审计脚本读取既有记录。DSH 命名及 `archive_` 文件保留历史用途，不能当成当前默认流水线。

[返回上一级说明](../README_ZH.md)
