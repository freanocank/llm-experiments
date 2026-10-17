# GRPO D：第500组验证预览

[English](README.md) | 中文

D正式训练第500组的**完整200条**保存译文已独立评分。训练奖励使用MetricX，本报告另计算COMET、中文corpus BLEU和chrF；既定的四节点最低MetricX选点规则没有改变。

| 指标 | 原B | D第250组 | D第500组 | DeepSeek |
|---|---:|---:|---:|---:|
| COMET ↑ | 0.82941377 | 0.83376565 | **0.83315308** | 0.84656762 |
| BLEU ↑ | 41.66612 | 43.88730 | **43.41707** | 46.34729 |
| chrF ↑ | 52.41027 | 53.71521 | **53.56892** | 55.41035 |
| MetricX ↓ | — | 2.95374852 | **2.88786216** | — |

相对第250组，MetricX下降0.06589，但COMET下降0.00061、BLEU下降0.47023；奖励指标与两个最终指标方向不一致。相对原B：COMET差+0.00374（95%配对区间−0.00127至+0.00839），BLEU差+1.75095（+0.37166至+2.90935）。相对DeepSeek：COMET差−0.01341（−0.02300至−0.00409），BLEU差−2.93022（−4.06116至−1.37282）。区间按21个隔离组、2000次配对重采样、seed42计算，未经多重比较校正。

这是反复查看开发验证集的中途预览，D还需完成750和1003两个预设节点；本节点尚未正式选中，也不能因COMET/BLEU走势而改选点。最终test与challenge未用；人工质量判断尚待进行。

本目录保留评分时验证输出的哈希、完整200条逐条译文与分数。`*.local.json`包含项目文本，仅在本机，不能当作公开仓库可下载附件。正式D完成后再将全轨迹与逐条译文并入Excel人工评价表。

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
