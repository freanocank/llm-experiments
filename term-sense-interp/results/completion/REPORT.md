# 实验补完状态与证据

更新：2026-09-17T18:55:55.533981+08:00

14B-Instruct：新 1353/1353，旧 300/300；并集 1653/1653，交集 0。新旧分层汇总，不计算混合准确率。
历史 25 个文件哈希检查：通过。

| 计划项 | 状态 | 已有唯一键 / 计划键 | 日志 |
|---|---|---:|---|
| 14bi-missing1353-v1 | complete | 1353 / 1353 | results/completion/logs/14bi-missing1353-v1.log |
| completion-14bi-fields-v1 | complete | 1717 / 1717 | results/completion/logs/completion-14bi-fields-v1.log |
| score-smoke-reference | complete | 2 / 2 | results/completion/logs/score-smoke-reference.log |
| score-smoke-candidate | complete | 2 / 2 | results/completion/logs/score-smoke-candidate.log |
| score-05b-v1 | complete | 1568 / 1568 | results/completion/logs/score-05b-v1.log |
| completion-05bi-fields-v1 | complete | 1568 / 1568 | results/completion/logs/completion-05bi-fields-v1.log |
| score-15b-v1 | complete | 1717 / 1717 | results/completion/logs/score-15b-v1.log |
| completion-15bi-fields-v1 | complete | 1717 / 1717 | results/completion/logs/completion-15bi-fields-v1.log |
| completion-15b-patch-v2 | complete | 8800 / 8800 | results/completion/logs/completion-15b-patch-v2.log |
| score-7b-v1 | complete | 1717 / 1717 | results/completion/logs/score-7b-v1.log |
| completion-7b-lens-v1 | complete | 1717 / 1717 | results/completion/logs/completion-7b-lens-v1.log |
| completion-7bi-fields-v1 | complete | 1717 / 1717 | results/completion/logs/completion-7bi-fields-v1.log |
| completion-7b-patch-v2 | complete | 8800 / 8800 | results/completion/logs/completion-7b-patch-v2.log |
| score-14b-v1 | complete | 1568 / 1568 | results/completion/logs/score-14b-v1.log |
| completion-14b-lens-v1 | complete | 1717 / 1717 | results/completion/logs/completion-14b-lens-v1.log |

## 可用于博客的范围

- 新结果仅在运行指纹标记 complete 且覆盖核验通过后可引用；candidate_scores.csv 是同模型、同指标的条件比较。
- 自由生成只能描述与候选字面一致；旧300条身份未验证，和新1353条分别报告。组合视图仅便于查找，逐行保留来源。
- 新 patching 使用等距离对照，末层不进入汇总。即使发生输出变化，也不自动证明语义机制。
- 旧 big 逐层曲线和旧软候选图表在对应重跑通过之前不可沿用。既有主读数与这些字段分开。
- item均值修复复用 results/repair_20260917/dsh002/evidence/claim_recheck.json，不额外推理。
- cond6−cond7只能称条件差值。候选语义（如 bomb、tank）及 needs_review 仍需人工判断；未进行独立人工盲审。
- 旧整词输出已在 summaries/wordlevel_*.literal-v2.jsonl 直接重判；没有重新生成，历史运行身份仍未验证。
- 所有运行保持本地现有权重、原定精度、单模型串行；未调用DSH、未下载模型、未新增费用。
