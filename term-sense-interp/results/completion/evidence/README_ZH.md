# 补测沿用了原来的输入和计分方式吗？

[English](README.md) | 中文 · [返回上一级](../README_ZH.md)

<!-- directory-readme: v1 -->

先查 final_source_index 找到结果来源。再核对输入文件校验值、候选分词边界和抽取的分数。准备合并回答时先查 freegen_coverage，尤其要区分旧的 300 条与新增 1,353 条 Instruct 回答。这些检查能复核数字怎么得来，译文质量另行判断。

### 结果来源与验收

[final_acceptance.json](final_acceptance.json) · [final_source_index.json](final_source_index.json) · [independent_verification.json](independent_verification.json)

### 历史文件、输入版本和回答覆盖范围

[freegen_coverage.json](freegen_coverage.json) · [frozen_input_hash_check.json](frozen_input_hash_check.json) · [historical_hash_check.json](historical_hash_check.json) · [historical_hashes.json](historical_hashes.json)

### 分词边界与计分一致性

[candidate_boundary_preflight.json](candidate_boundary_preflight.json) · [candidate_score_equivalence.json](candidate_score_equivalence.json)

### 抽查的原始分数

[score-05b-v1-selected-logits.json](score-05b-v1-selected-logits.json) · [score-14b-v1-selected-logits.json](score-14b-v1-selected-logits.json) · [score-15b-v1-selected-logits.json](score-15b-v1-selected-logits.json) · [score-7b-v1-selected-logits.json](score-7b-v1-selected-logits.json) · [score-smoke-candidate-selected-logits.json](score-smoke-candidate-selected-logits.json)

### 最后一次进度记录

[heartbeat_latest.json](heartbeat_latest.json)
