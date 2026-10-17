# 残差模长干预：描述性结果

[English](README.md) | 中文

已在 Qwen/Qwen2.5-1.5B-Instruct、未量化 CPU FP32 上完成。原定 7B 路径在数值检查或加载阶段失败；本批按原方案允许的小模型回退单独报告。

任务有效性限制：干净基线仅 15/60 满足后来定义的中文短答形式代理。本批干预前未做任务准入，不能据此得出生成译义结论；数值和传播观察需按这个边界使用。

60 条合成样本、10 个词目，共 1,782 条设计记录：60 条干净基线、54 个短测条件、12 个末层对照、1,512 个探索条件、144 个留出验证干预。其中探索集 252 条 alpha=1 明确复用基线；短测样本与探索集重叠，不增加独立样本数。

仅用 36 条探索样本选择缩小、放大各一个条件，并在生成验证集之前冻结。验证为 4 个留出词目的 24 句，比较目标词、功能词、读出位置。层号从 0 开始。未训练，也未下载新模型。

| 层／倍数 | 总分差的平均变化 | 每 token 均分差的平均变化 | 文本改变／24 | 预设词形匹配：基线到干预／24 |
|---|---:|---:|---:|---:|
| 3 / 0.5 | -0.2140 | -0.0806 | 8 | 4 → 8 |
| 3 / 2.0 | -0.2749 | -0.2221 | 5 | 4 → 6 |

总分差增加表示这个评分规则更偏向预设正确候选，不等于生成译文变好。候选长度可能不同，因此总 log 概率差和每 token 平均差分别报告。表中的 accepted form 是自动字串匹配，不是人工正确率。

留出目标词条件中分数变化最大的六个样例（测量后挑选，仅作描述）：

| Sample | Layer / alpha | Raw decoded output | Delta total margin |
|---|---:|---|---:|
| coach_bus_03 | 3 / 0.5 | coach | -4.6666 |
| bark_dog_01 | 3 / 0.5 | 吠 | +3.8645 |
| bark_tree_03 | 3 / 0.5 | 树皮 | -3.4036 |
| coach_bus_01 | 3 / 0.5 | coach | -3.2053 |
| coach_bus_01 | 3 / 2.0 | coach | -3.1357 |
| bark_tree_01 | 3 / 0.5 | 树干被厚厚的树皮覆盖。 | -2.1993 |


- [Summary](summary.json) and [independent validation](independent-validation.json).
- [All 1,782 output records with empty human-review columns](all-output-review.csv).
- [Condition statistics](condition-summary.csv) and [held-out lemma statistics](validation-by-lemma.csv).
- [Exploration](figures/exploration.png), [position controls](figures/validation.png), [module trajectories](figures/trajectories.png), [shared-prefix KL](figures/shared-prefix.png).

完整下一 token 向量保留在本地并登记 SHA-256。独立核查重算首 token 概率和 KL，核对分数算术、设计覆盖、冻结选择与运行时检查；后续 token 概率保留为原始测量，没有重新调用模型，也未做独立人工语义审核。失败和中断批次单独保留。验证只有四个词目，不据此主张显著性或普遍翻译质量提升。
