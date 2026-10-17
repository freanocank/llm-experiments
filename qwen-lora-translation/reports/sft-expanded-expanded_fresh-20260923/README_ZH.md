# 扩大真实语料 SFT：从基座训练

[English](README.md) | 中文

已完成 6,463 次更新及全部 200 条验证翻译评分。7 个预设检查点中，第 6,463 步的参考 token 加权验证 loss 最低（1.27362132），据此选点。模型重新加载 loss 差 0、贪心 token 一致，基座权重未改。

| 系统 | COMET | BLEU | chrF |
|---|---:|---:|---:|
| 基座 | 0.81678029 | 37.00482 | 47.93549 |
| 原 B，1,006 条、lr1e-5 | 0.82941377 | 41.66612 | 52.41027 |
| 扩大 fresh，6,463 条、lr5e-6 | **0.83642388** | **43.67481** | **53.87464** |
| DeepSeek Flash | 0.84656762 | 46.34729 | 55.41035 |

扩大 fresh 的均值高于此前已完成本地组，仍未超过 DeepSeek。相对 DeepSeek 的 COMET 差为 −0.01014（95% −0.01730 至 −0.00250），BLEU 差为 −2.67248（−3.76875 至 −0.87301）。相同 lr5e-6 小数据对照请看[独立补充](../sft-expanded-matched-control-fresh-20260923/README_ZH.md)，不能将原 B 当作 continue 的初始化。

全部原始译文保留：无空输出、无生成达到上限；9 条结构风险只是规则提示，未经人工确认。COMET 对所有 200 条全文评分，不截断或筛掉长条目。结果对象中的 `COMET_BLEU=PENDING_SEPARATE_SCORING` 是原训练输出的历史字段；本目录 `aggregate_metrics` 与逐条评分记录证明后续评分已完成，原证据未改写。

本实验同时增加语料量和更新预算（179,858 监督 token），不是只改变数据量的固定算力实验。单种子、验证集反复用于选点和探索；配对区间按 21 个泄漏隔离组、2,000 次重采样、种子42计算，未经多重比较校正。普通 test 与 challenge 未生成，不能作为独立测试胜出结论。

<!-- directory-readme: v1 -->

| 文件 | 用途 |
|---|---|
| [analysis-manifest.json](analysis-manifest.json) | 已完成分析文件哈希 |
| [analysis-started.json](analysis-started.json) | 分析开始记录 |
| [analyze_expanded_sft.py](analyze_expanded_sft.py) | 冻结分析源码副本 |
| [analyze_sft_ablation.py](analyze_sft_ablation.py) | 冻结分析源码副本 |
| [comet_worker.log](comet_worker.log) | COMET评分日志 |
| `comparison.local.json`（仅本地） | 200条原文、参考、各系统译文及分数 |
| `expanded_fresh_scores.local.json`（仅本地） | 全部200条COMET评分 |
| [grpo_client.py](grpo_client.py) | 冻结分析源码副本 |
| [grpo_reward_worker.py](grpo_reward_worker.py) | 冻结分析源码副本 |
| [grpo_rewards.py](grpo_rewards.py) | 冻结分析源码副本 |
| [sft_support.py](sft_support.py) | 冻结分析源码副本 |
| [summary.json](summary.json) | 完整指标、区间及原训练结果 |
| [training_steps.json](training_steps.json) | 6463步训练数据 |
