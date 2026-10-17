# 扩大 SFT 与同学习率小数据对照

[English](README.md) | 中文

该补充已实际执行，使用完整 200 条／21 组缓存译文与分数，没有重新推理。输入哈希与原始 lr5e-6 adapter 来源、ID／原文／参考逐条一致；未改动主分析或训练选择规则。

| 系统 | COMET | BLEU | chrF |
|---|---:|---:|---:|
| 小数据 rank8／lr5e-6，1,006 条 | 0.83157228 | 42.23533 | 52.70848 |
| 扩大 fresh，6,463 条 | 0.83642388 | 43.67481 | 53.87464 |
| 差值 | +0.00485159 | +1.43947 | +1.16616 |
| 配对95%区间 | −0.00042614 至 +0.01036894 | +0.02135 至 +3.05707 | −0.12332 至 +2.54398 |

COMET／chrF 区间仍含0，不能据此宣称稳定胜出；BLEU的描述性区间高于0。扩大语料同时增加更新预算，单种子且反复使用验证集，区间未经多重比较校正。仍低于DeepSeek；最终test与challenge未用。

原 B 学习率为1e-5；本次对照是1e-5减半的小数据组，也是尚在训练的 expanded_continue 的真实初始化，二者不能混用。continue 完成后应新建包含两组的补充目录，保留本报告。

<!-- directory-readme: v1 -->

| 文件 | 用途 |
|---|---|
| [analysis-manifest.json](analysis-manifest.json) | 本补充的文件哈希 |
| [analyze_expanded_sft_matched_control.py](analyze_expanded_sft_matched_control.py) | 冻结分析源码副本 |
| [analyze_sft_ablation.py](analyze_sft_ablation.py) | 冻结分析源码副本 |
| [bootstrap_deltas.json](bootstrap_deltas.json) | 2000次配对分组重采样差值 |
| `comparison.local.json`（仅本地） | 200条各系统并排原文译文及分数 |
| [frozen_protocol.json](frozen_protocol.json) | 原扩大SFT协议副本 |
| [grpo_client.py](grpo_client.py) | 冻结分析源码副本 |
| [input-provenance.json](input-provenance.json) | 输入来源与全链路哈希核验 |
| [sft_support.py](sft_support.py) | 冻结分析源码副本 |
| [summary.json](summary.json) | 相同起点的指标、区间与完整限制 |
