# 全 32 层 rank16：200 条开发验证译文

新组从同一 Qwen3.5-4B 4-bit 基座训练，使用与全 32 层 rank8 组完全相同的 6463 条真实项目译文、顺序、学习率 5e-6、LoRA scale20、prompt 和解码设置；唯一预定训练数值变化是 rank8→16。七个预定检查点中，第 6463 步验证 loss 最低（1.226118），因此选该适配器。训练完成 6463 步／179858 个监督 token，重载核验通过；200 条原始译文均非空，没有达到生成上限。运行输入和输出哈希见[运行记录](../../runs/2026-09-23_sft_expanded_depth32_rank16_02/run-manifest.json)，完整训练曲线见[曲线报告](../sft-expanded-depth32-rank16-progress-20260923-final/manifest.json)。

| 系统 | COMET | BLEU | chrF |
|---|---:|---:|---:|
| 全 32 层 rank8 | 0.842254 | 44.667328 | 54.708829 |
| 全 32 层 rank16 | 0.842235 | 45.935870 | 55.672449 |
| DeepSeek Flash，原单轮 | 0.846568 | 46.347290 | 55.410353 |
| DeepSeek Flash，另跑 10 轮的均值 | 0.846274 | 46.529031 | 55.263358 |

相对同配置 rank8，rank16 的 BLEU 增加 1.26854、chrF 增加 0.96362，而 COMET 差为 −0.000019，基本持平。21 个隔离组的配对 bootstrap 95% **描述区间**：BLEU [+0.33095, +2.10005]，COMET [−0.00414, +0.00363]。相对 DeepSeek 10 轮均值，rank16 仍低约 0.00404 COMET 和 0.59316 BLEU，没有同时超过两个主指标。原单轮和新增十轮分开列示，没有择优拼接。

[配对报告](../sft-expanded-depth32-rank16-vs-rank8-20260923/summary.json)保留区间与逐条对照；本目录 `comparison.local.json` 包含 200 条源文、参考与译文，`expanded_depth32_rank16_scores.local.json` 含逐条 COMET，`analysis-manifest.json` 封存评分代码与哈希。该验证集已反复用于开发选型，只有一个本地种子，区间未作多重比较校正；最终 test／challenge 未用。自动评分不是人工本地化判断。
