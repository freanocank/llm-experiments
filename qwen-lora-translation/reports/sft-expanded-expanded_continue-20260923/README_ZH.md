# 扩大真实语料 SFT：从小数据适配器续训

[English](README.md) | 中文

已完成6,463次更新及完整200条验证翻译评分。7个预设检查点中，第6463步验证loss最低（1.27379942），据此选点。重载loss差0、贪心token一致，基座权重未改。

| 系统 | COMET | BLEU | chrF |
|---|---:|---:|---:|
| 基座 | 0.81678 | 37.00482 | 47.93549 |
| 原B（1006条） | 0.82941 | 41.66612 | 52.41027 |
| 扩大续训（6463条） | **0.83446** | **44.44966** | **54.47295** |
| DeepSeek Flash | 0.84657 | 46.34729 | 55.41035 |

相对DeepSeek：COMET差-0.01211（95%配对区间-0.01980至-0.00376），BLEU差-1.89763（-2.87707至-0.07350）。续训的BLEU高于扩大fresh，COMET低于fresh；[相同起点补充对照](../sft-expanded-matched-control-both-20260923/README_ZH.md)给出配对区间。

200条无空译文、无生成达上限；7条结构风险标记尚未经人工判定。全部COMET全文评分，没有截断或筛除。训练结果对象中的`COMET_BLEU=PENDING_SEPARATE_SCORING`是历史训练结束时字段；本目录的评分已完成，原证据未改写。

续训从先前经开发集选择的小数据lr5e-6适配器开始，重新建立优化器，再用同一6463条训练；因此相对fresh包含额外的先前训练，不能仅归因为初始化。单种子且反复查看开发集，21隔离组、2000次配对重采样的95%描述区间未经多重比较校正。最终test/challenge未使用。

<!-- directory-readme: v1 -->

| 文件 | 用途 |
|---|---|
| [analysis-manifest.json](analysis-manifest.json) | 分析文件哈希 |
| [analysis-started.json](analysis-started.json) | 分析运行记录 |
| [analyze_expanded_sft.py](analyze_expanded_sft.py) | 冻结分析代码副本 |
| [analyze_sft_ablation.py](analyze_sft_ablation.py) | 冻结分析代码副本 |
| [comet_worker.log](comet_worker.log) | COMET工作进程日志 |
| `comparison.local.json`（仅本地） | 逐条全文与分数 |
| `expanded_continue_scores.local.json`（仅本地） | 逐条全文与分数 |
| [grpo_client.py](grpo_client.py) | 冻结分析代码副本 |
| [grpo_reward_worker.py](grpo_reward_worker.py) | 冻结分析代码副本 |
| [grpo_rewards.py](grpo_rewards.py) | 冻结分析代码副本 |
| [sft_support.py](sft_support.py) | 冻结分析代码副本 |
| [summary.json](summary.json) | 指标、区间与运行结果 |
| [training_steps.json](training_steps.json) | 6463步日志 |
