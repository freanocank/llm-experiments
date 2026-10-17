# 扩充真实语料后全32层 SFT：完整验证评分

从相同 Qwen3.5-4B 4-bit 基座重新训练全32层、rank8 LoRA。v2 训练集保留 v1 的6463条，再加入465条经既定 QE 筛查的真实 lore／普通 UI 译文，共6928条、193092个监督 token；batch1、学习率5e-6、scale20、seed42和 prompt 不变。第6928步的验证 loss **1.22488362** 是七个预定检查点中的最低值，因此按冻结规则选此权重。适配器重载一致、基座不变；完整200条开发验证译文无空白或生成上限触发。

| 系统 | COMET | BLEU | chrF |
|---|---:|---:|---:|
| 原版 Qwen | 0.81678029 | 37.0048 | 47.9355 |
| 原1006条 SFT | 0.82941377 | 41.6661 | 52.4103 |
| 扩充语料 v2 | **0.84134056** | **45.2629** | **55.0134** |
| DeepSeek Flash 原单轮 | 0.84656762 | 46.3473 | 55.4104 |

相对 DeepSeek 原单轮，v2 的 COMET 差 **−0.00522706**、BLEU 差 **−1.08434**。本组仍未达到“COMET 和 BLEU 同时超过 DeepSeek”的目标；DeepSeek 另十轮均值与 v1 直接配对见[差异报告](../sft-expanded-depth32-lore-ui-vs-v1-20260923/README_ZH.md)。`comparison.local.json`保留同 ID 的原文、参考与各系统完整译文，`expanded_depth32_lore_ui_scores.local.json`保留逐条得分，`training_steps.json`保留6928步曲线原数据。`analysis-manifest.json`的12个文件 SHA 已逐项复核；200条评分、运行输入／输出哈希与译文 ID 已独立核验。

这是反复用于开发的同一200条验证集，不能当最终泛化结论。自动 QE 和结构风险标记不能代替本地化人员的语义判断。最终 test／challenge 未使用。
