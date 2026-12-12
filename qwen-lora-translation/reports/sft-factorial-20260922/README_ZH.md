# 提高 LoRA 的秩以后，减半学习率还有用吗？

[English](README.md) | 中文

<!-- directory-readme: v1 -->

看过前三种设置的结果后，我们补做了第四种组合。LoRA 的秩为 16，学习率为 `5e-6`，共更新 1,006 步，计入损失的词元有 39,688 个。轮末验证损失 1.34499，COMET 0.83003，BLEU 42.3417，chrF 52.7639。

与秩相同、学习率为 `1e-5` 的版本相比，BLEU 提高 1.0407，95% 配对区间为 [0.0253, 2.1299]。COMET 提高 0.00491，但区间 [−0.00019, 0.01133] 包含零。在低学习率下比较秩 8 和 16，两项区间都包含零。看不出两项设置之间有明确的交互作用。

这些结果来自一个随机种子的开发集比较，原来 GRPO 的起点没有改变。[四组对照](../../docs/10-SFT参数对照.md) · [完整汇总](factorial-summary.json) · [训练步骤](factorial-training-steps.json)

逐条译文和分数以 `*.local.json` 保留在本机。

## 相关文件

[analysis-manifest.json](analysis-manifest.json) · [analysis-started.json](analysis-started.json) · [analyze_sft_ablation.py](analyze_sft_ablation.py) · [analyze_sft_factorial.py](analyze_sft_factorial.py) · [bootstrap_deltas.json](bootstrap_deltas.json) · [comet_worker.log](comet_worker.log) · [evaluation.lock.txt](evaluation.lock.txt) · [factorial-manifest.json](factorial-manifest.json) · [grpo_client.py](grpo_client.py) · [grpo_reward_worker.py](grpo_reward_worker.py) · [grpo_rewards.py](grpo_rewards.py) · [sft_support.py](sft_support.py) · [summary.json](summary.json) · [training_steps.json](training_steps.json)

[返回报告索引](../README_ZH.md)
