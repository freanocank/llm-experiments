# 扩大SFT相同起点对照预检

[English](README.md) | 中文

<!-- directory-readme: v1 -->

这里只完成历史lr5e-6对照的来源／adapter／200条指标重算预检，没有分析尚未完成的扩大SFT。COMET 0.8315722850、BLEU 42.23533312、chrF 52.70848165。新结果须等正式报告完成后单独运行补充脚本，不能把本预检当训练结果。

- [analysis-manifest.json](analysis-manifest.json)
- [analyze_expanded_sft_matched_control.py](analyze_expanded_sft_matched_control.py)
- [analyze_sft_ablation.py](analyze_sft_ablation.py)
- [bootstrap_deltas.json](bootstrap_deltas.json)
- `comparison.local.json` (local text)
- [frozen_protocol.json](frozen_protocol.json)
- [grpo_client.py](grpo_client.py)
- [input-provenance.json](input-provenance.json)
- [sft_support.py](sft_support.py)
- [summary.json](summary.json)
