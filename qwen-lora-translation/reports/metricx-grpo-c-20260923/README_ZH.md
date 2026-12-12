# C 组不加多样性奖励，为什么选第 500 组？

[English](README.md) | 中文

<!-- directory-readme: v1 -->

C 组先从第一轮监督微调的模型开始，再对 1,003 条原文各生成四个候选，共 4,012 份译文。38 组的四个候选奖励完全相同，无法区分优劣，因此实际更新了 965 次。

训练期间固定保存四个版本。按照事先的约定，选中验证集平均 MetricX 最低的第 500 组。用另一个评分模型 COMET 复核完整的 200 条验证译文，平均为 0.83159208。BLEU 为 43.12830，chrF 为 52.76144。这三项仍低于同批 DeepSeek。

200 条都正常结束，没有空译文。格式规则标记了 12 条需要检查的译文，具体是否出错还要看上下文。程序核对了重新加载后的数值和底座文件指纹。逐条译文与分数保留在本机。

[四个版本的结果](summary.json) · [训练记录](training_steps.json) · [与 D、F 组比较](../metricx-queue-20260922/README_ZH.md)

## 相关文件

[analysis-manifest.json](analysis-manifest.json) · [analysis-started.json](analysis-started.json) · [analyze_metricx_grpo.py](analyze_metricx_grpo.py) · [analyze_sft_ablation.py](analyze_sft_ablation.py) · [bootstrap_deltas.json](bootstrap_deltas.json) · [comet_worker.log](comet_worker.log) · [corpus_rules.py](corpus_rules.py) · [grpo_client.py](grpo_client.py) · [grpo_reward_worker.py](grpo_reward_worker.py) · [grpo_rewards.py](grpo_rewards.py) · [sft_support.py](sft_support.py)

[返回报告索引](../README_ZH.md)
