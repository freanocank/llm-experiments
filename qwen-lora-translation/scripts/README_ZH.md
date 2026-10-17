# 可用脚本

[English](README.md) | 中文

<!-- directory-readme: v1 -->

已实现数据准备、SFT、原版／SFT／DeepSeek验证集生成、COMET评分和配对指标报告；GRPO运行器仍待实现。

- [preflight.py](preflight.py) — 离线硬件、模型文件与安装包盘点
- [build_synthetic_dataset.py](build_synthetic_dataset.py) — 确定性导出已撰写数据；拒绝覆盖已有目录
- [audit_synthetic_dataset.py](audit_synthetic_dataset.py) — 分组泄漏、格式、术语与哈希等检查

- [inspect_paratranz_archive.py](inspect_paratranz_archive.py) — 离线压缩包／本地化文件盘点；不解压执行、不导入双语库、不调用模型
- [align_ek2_localization.py](align_ek2_localization.py) — 本地英中配对及候选分类；不冻结正式分集、不调用模型

- [corpus_rules.py](corpus_rules.py) — 批量标签、结构筛选、脚本关系与近重复归组
- [prepare_real_corpus.py](prepare_real_corpus.py) — 保留真实译文，本地分词检查，按组分集并导出；拒绝覆盖
- [audit_real_corpus.py](audit_real_corpus.py) — 检查数据完整性和导出格式，可封存一个新建待审计包
- [test_corpus_rules.py](test_corpus_rules.py) — 八项不加载模型的规则与分组测试


- [run_ek2_sft.py](run_ek2_sft.py) — 使用现有 MLX-VLM 加载器及 LoRA 模块进行离线纯文本训练，只读取 train／valid
- [sft_support.py](sft_support.py) — 精确分词与监督范围、代码／环境快照、运行事件和文件哈希
- [report_sft_run.py](report_sft_run.py) — 复核已完成 SFT，生成损失曲线和文章统计，不加载模型

- [plot_sft_resources.py](plot_sft_resources.py) — 逐步loss、梯度、耗时、token和Metal内存图表
- [run_valid_comparison.py](run_valid_comparison.py) — 固定200条验证集原版／SFT试译及事前100条抽样
- [prepare_comet.py](prepare_comet.py) — 下载并校验固定COMET及编码器配置／分词器，不重复下载编码器权重
- [score_valid_comet.py](score_valid_comet.py) — 离线技术试验与原版／SFT／DeepSeek完整验证集COMET评分
- [run_deepseek_valid.py](run_deepseek_valid.py) — 官方DeepSeek Flash API，同一提示词；只读取本机密钥，不写入记录
- [analyze_valid_comparison.py](analyze_valid_comparison.py) — 全部200条语料级BLEU、chrF、COMET及配对分组bootstrap
- [render_valid_comparison.py](render_valid_comparison.py) — 三组译文逐条网页、案例和指标图，数据仅本地保存

[上一级](../README_ZH.md)

- [build_experiment_workbook.mjs](build_experiment_workbook.mjs) — 用官方Artifact工具生成可编辑工作簿，拒绝覆盖已有评价。
- [update_sft_epoch_workbook.mjs](update_sft_epoch_workbook.mjs) — 按条目ID追加多轮SFT结果，备份并核对原有评价不变。
- [run_sft_epochs.py](run_sft_epochs.py) — 连续4轮纯SFT，第1轮精确重放后保留Adam状态。
- [analyze_sft_epochs.py](analyze_sft_epochs.py) — 完成四轮后复核全部200条，比较六个系统并按泄漏分组计算配对区间。
- [run_ek2_grpo.py](run_ek2_grpo.py) / [grpo_policy.py](grpo_policy.py) — 原生MLX GRPO技术实现；当前概率一致性检查未通过。
- [grpo_rewards.py](grpo_rewards.py) / [grpo_reward_worker.py](grpo_reward_worker.py) / [grpo_client.py](grpo_client.py) — 中文奖励与隔离COMET评分进程。
- [check_grpo_probability_paths.py](check_grpo_probability_paths.py) — 无参数更新的采样／完整序列概率路径诊断。

- [run_sft_ablation.py](run_sft_ablation.py) — 固定一轮参数试验、译文生成及Adam状态保存。
- [sample_training_resources.py](sample_training_resources.py) — 有界只读并发资源采样。

- [analyze_sft_ablation.py](analyze_sft_ablation.py) — 对完成的参数试验评分，并计算配对分组区间。
- [update_sft_ablation_workbook.mjs](update_sft_ablation_workbook.mjs) — 追加参数试验结果，保留原有人工标注。

- [grpo_precision.py](grpo_precision.py) — 进程内精度转换与完整性检查.

- [check_grpo_precision.py](check_grpo_precision.py) — 缓存与完整序列概率的成对诊断.

- [grpo_native_eval.py](grpo_native_eval.py) — 独立的历史推理精度评测进程.

- [check_grpo_native_evaluation.py](check_grpo_native_evaluation.py) — 原SFT全部200条验证译文逐token复核.

- [run_grpo_batch.py](run_grpo_batch.py) — 带技术门槛与汇总的双任务训练队列.

- [analyze_grpo.py](analyze_grpo.py) — 完整GRPO组的验证指标、逐条对照与配对区间.

- [update_grpo_workbook.mjs](update_grpo_workbook.mjs) — 追加GRPO结果和原生图表，保留人工评价.

- [prepare_shared_project_assets.py](prepare_shared_project_assets.py) — 仅从SFT训练集冻结候选用语。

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
