# MetricX GRPO D 正式结果

[English](README.md) | 中文

D从原B适配器起跑，完成1003组／4012候选、982次参数更新；21组奖励零方差未更新。四个预设检查点的MetricX依次为2.95375、2.88786、2.91769、**2.88534**，按事先固定的最低规则选中第1003组。所选适配器重载检查通过，基座权重未改变。

| 系统 | COMET | BLEU | chrF |
|---|---:|---:|---:|
| 原B SFT | 0.82941377 | 41.66612 | 52.41027 |
| D所选1003组 | **0.83365323** | **43.76303** | **53.82891** |
| DeepSeek Flash | 0.84656762 | 46.34729 | 55.41035 |

相对原B，D的COMET高0.00423947（95%配对区间+0.00031367至+0.00792574），BLEU高2.09691（+1.30190至+2.91646）；区间由同一组2000次分组bootstrap抽样中的`D_minus_E − B_minus_E`逐次相减得到，原始数组见`bootstrap_deltas.json`。相对DeepSeek，COMET仍低0.01291439（−0.02169036至−0.00460521），BLEU低2.58426（−3.55091至−0.84000）。训练奖励MetricX的改善没有让D追上DeepSeek。

所选第1003组200条译文全文评分：无空输出、无达生成上限；8条结构风险提示未人工判定。全部14份分析文件哈希、200条ID与分数、1003组训练顺序、四节点选点规则已核验。第250／500／750组另有完整预览，不能因别的指标较高而临时改选点。这里反复查看开发验证集，单种子，配对区间未经多重比较校正；最终test/challenge未用，人工评价待做。原始训练与评分见下列文件。

<!-- directory-readme: v1 -->

| 文件 | 内容 |
|---|---|
| [analysis-manifest.json](analysis-manifest.json) | 封存分析文件 |
| `D_selected_scores.local.json`（仅本机） | 完整译文或逐条分数 |
| [analysis-started.json](analysis-started.json) | 训练数据与分析依据 |
| [analyze_metricx_grpo.py](analyze_metricx_grpo.py) | 训练数据与分析依据 |
| [analyze_sft_ablation.py](analyze_sft_ablation.py) | 训练数据与分析依据 |
| [bootstrap_deltas.json](bootstrap_deltas.json) | 训练数据与分析依据 |
| [comet_worker.log](comet_worker.log) | 训练数据与分析依据 |
| `comparison.local.json`（仅本机） | 完整译文或逐条分数 |
| [corpus_rules.py](corpus_rules.py) | 训练数据与分析依据 |
| [grpo_client.py](grpo_client.py) | 训练数据与分析依据 |
| [grpo_reward_worker.py](grpo_reward_worker.py) | 训练数据与分析依据 |
| [grpo_rewards.py](grpo_rewards.py) | 训练数据与分析依据 |
| [sft_support.py](sft_support.py) | 训练数据与分析依据 |
| [summary.json](summary.json) | 指标、区间与全部检查点 |
| [training_steps.json](training_steps.json) | 训练数据与分析依据 |
