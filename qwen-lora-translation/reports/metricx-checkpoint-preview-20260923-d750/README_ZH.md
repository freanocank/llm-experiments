# GRPO D：第750组验证预览

[English](README.md) | 中文

D正式训练第750组的完整200条保存译文已独立评分。训练奖励使用MetricX，本报告另计算COMET、中文corpus BLEU和chrF；四节点最低MetricX选点规则不变。

| 指标 | 原B | D250 | D500 | D750 | DeepSeek |
|---|---:|---:|---:|---:|---:|
| COMET ↑ | 0.82941 | 0.83377 | 0.83315 | **0.83365** | 0.84657 |
| BLEU ↑ | 41.66612 | 43.88730 | 43.41707 | **43.34261** | 46.34729 |
| chrF ↑ | 52.41027 | 53.71521 | 53.56892 | **53.56448** | 55.41035 |
| MetricX ↓ | — | 2.95375 | 2.88786 | **2.91769** | — |

相对D500，MetricX高0.02983（较差），COMET高0.00050，BLEU低0.07446；各指标方向不一致。相对原B：COMET差+0.00424（95%配对区间0.00029至+0.00792），BLEU差+1.67650（+0.77382至+2.54906）。相对DeepSeek：COMET差-0.01292，BLEU差-3.00468。区间按21隔离组、2000次配对重采样、seed42计算，未经多重比较校正。

这是反复查看开发验证集的中途预览；D仍须完成1003组，再按预设规则选点。最终test与challenge未用；人工评价待完成。`*.local.json`包含项目文本，仅在本机。D正式完成后将全轨迹和译文并入Excel人工评价表。

<!-- directory-readme: v1 -->

| 文件 | 内容 |
|---|---|
| [analyze_sft_ablation.py](analyze_sft_ablation.py) | 冻结分析代码副本 |
| [comet_worker.log](comet_worker.log) | COMET评分服务日志 |
| `comparison.local.json`（仅本机） | 完整验证译文及逐条分数 |
| [grpo_client.py](grpo_client.py) | 冻结分析代码副本 |
| [grpo_reward_worker.py](grpo_reward_worker.py) | 冻结分析代码副本 |
| [grpo_rewards.py](grpo_rewards.py) | 冻结分析代码副本 |
| [manifest.json](manifest.json) | 封存文件哈希 |
| [score_metricx_checkpoint.py](score_metricx_checkpoint.py) | 冻结分析代码副本 |
| [sft_support.py](sft_support.py) | 冻结分析代码副本 |
| [summary.json](summary.json) | 指标、配对区间与来源哈希 |
| `validation_snapshot.local.json`（仅本机） | 完整验证译文及逐条分数 |
