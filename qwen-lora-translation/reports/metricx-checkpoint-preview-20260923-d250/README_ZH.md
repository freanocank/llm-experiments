# GRPO D：第250组验证预览

[English](README.md) | 中文

本报告在D正式训练继续运行时，对第250组保存的**完整200条**译文独立运行COMET、中文corpus BLEU和chrF。训练奖励仍是MetricX，全部候选全文评分；本报告没有改写checkpoint选择规则。

| 指标 | 原B | D第250组 | DeepSeek |
|---|---:|---:|---:|
| COMET ↑ | 0.82941377 | **0.83376565** | 0.84656762 |
| BLEU ↑ | 41.66612 | **43.88730** | 46.34729 |
| chrF ↑ | 52.41027 | **53.71521** | 55.41035 |
| MetricX ↓ | — | 2.95374852 | — |

相对原B：COMET差+0.00435（95%配对区间−0.00079至+0.00889），BLEU差+2.22119（+1.20360至+3.17522）。相对DeepSeek：COMET差−0.01280（−0.02119至−0.00493），BLEU差−2.45999（−3.44752至−0.88518）。区间按21个隔离组、2000次配对重采样、seed42计算，未经多重比较校正。

这是反复查看的开发验证集的**中途预览**，不是正式D选中结果。D必须完成1003组，再按四个预设节点的平均MetricX最低选点；不能因本节点COMET较高而提前选中。普通test和challenge未使用，人工译文评价尚未完成。

本目录封存评分时读取的验证输出哈希、200条并排译文和全部COMET分数。`*.local.json`仅本机可用，包含项目文本，不作为公开仓库可下载文件；图表和Excel会在正式D完成后汇入对照工作簿。

<!-- directory-readme: v1 -->

| 文件 | 内容 |
|---|---|
| [analyze_sft_ablation.py](analyze_sft_ablation.py) | 冻结分析代码副本 |
| [comet_worker.log](comet_worker.log) | COMET评分服务日志 |
| `comparison.local.json`（仅本机） | 200条原始译文及逐条分数 |
| [grpo_client.py](grpo_client.py) | 冻结分析代码副本 |
| [grpo_reward_worker.py](grpo_reward_worker.py) | 冻结分析代码副本 |
| [grpo_rewards.py](grpo_rewards.py) | 冻结分析代码副本 |
| [manifest.json](manifest.json) | 封存文件哈希 |
| [score_metricx_checkpoint.py](score_metricx_checkpoint.py) | 冻结分析代码副本 |
| [sft_support.py](sft_support.py) | 冻结分析代码副本 |
| [summary.json](summary.json) | 指标、配对区间、来源哈希和限制 |
| `validation_snapshot.local.json`（仅本机） | 200条原始译文及逐条分数 |
