# 扩大SFT：相同学习率对照与续训比较

[English](README.md) | 中文

完整200条／21组已从冻结译文与COMET分数复核，未重新推理；输入来源和9份分析文件哈希一致。

| 系统 | COMET | BLEU | chrF |
|---|---:|---:|---:|
| 小语料rank8／lr5e-6（1006条） | 0.83157 | 42.23533 | 52.70848 |
| 扩大fresh（6463条） | 0.83642 | 43.67481 | 53.87464 |
| 扩大continue（6463条续训） | 0.83446 | 44.44966 | 54.47295 |
| DeepSeek Flash | 0.84657 | 46.34729 | 55.41035 |

| 差值及95%配对区间 | COMET | BLEU | chrF |
|---|---:|---:|---:|
| fresh−小数据 | +0.00485 (-0.00043…+0.01037) | +1.43947 (+0.02135…+3.05707) | +1.16616 (-0.12332…+2.54398) |
| continue−小数据 | +0.00289 (-0.00185…+0.00748) | +2.21433 (+0.99616…+3.31726) | +1.76447 (+0.81993…+2.70346) |
| continue−fresh | -0.00196 (-0.00510…+0.00099) | +0.77486 (-0.57940…+1.98117) | +0.59831 (-0.60872…+1.83831) |
| continue−DeepSeek | -0.01211 (-0.01980…-0.00376) | -1.89763 (-2.87707…-0.07350) | -0.93740 (-1.99379…+0.10841) |

continue比fresh的COMET低0.00196、BLEU高0.77486；两项配对区间均跨0。两组都未在COMET和BLEU均值上超过DeepSeek。训练损失下降不能替代翻译评分。

小语料lr5e-6组是continue的真实起点，不是原B（lr1e-5）。fresh和小语料组同时改变训练条数与更新预算；continue从已按开发集选出的适配器出发，具有额外1006步历史训练。单种子、重复开发集探索，2000次分组重采样区间未经多重比较校正；test/challenge未用，人工译文评价待做。

<!-- directory-readme: v1 -->

| 文件 | 用途 |
|---|---|
| [analysis-manifest.json](analysis-manifest.json) | 封存文件哈希 |
| [analyze_expanded_sft_matched_control.py](analyze_expanded_sft_matched_control.py) | 冻结分析代码副本 |
| [analyze_sft_ablation.py](analyze_sft_ablation.py) | 冻结分析代码副本 |
| [bootstrap_deltas.json](bootstrap_deltas.json) | 配对重采样差值 |
| `comparison.local.json`（仅本地） | 完整对照及逐条分数 |
| [frozen_protocol.json](frozen_protocol.json) | 扩大SFT原协议 |
| [grpo_client.py](grpo_client.py) | 冻结分析代码副本 |
| [input-provenance.json](input-provenance.json) | 来源与哈希核对 |
| [sft_support.py](sft_support.py) | 冻结分析代码副本 |
| [summary.json](summary.json) | 指标、配对区间与限制 |
