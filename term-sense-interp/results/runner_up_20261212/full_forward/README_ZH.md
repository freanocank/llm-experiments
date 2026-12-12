# 完整提示的首步敏感性检验

[English](README.md) | 中文

<!-- directory-readme: v1 -->

[两款模型的对照汇总](summary.json)。保持分批和顺序不变，不用前缀缓存。每个模型对 3,840 条完整提示重新计算首步分数。没有生成后文，没有增加翻译样本。

- qwen　[配置](qwen_settings.json) · [记录](qwen_records.jsonl) · [日志](qwen.log) · [回执](qwen_finished.json)
- yi　[配置](yi_settings.json) · [记录](yi_records.jsonl) · [日志](yi.log) · [回执](yi_finished.json)
