# 9 月补测补了什么，还留下什么问题？

[English](README.md) | 中文 · [返回上一级](../README_ZH.md)

<!-- directory-readme: v1 -->

14B Instruct 早期只保存了 300 条回答，运行信息不足，无法核实当时的配置。后来另行生成了缺失的 1,353 条。下方合并表为每一行注明来源，两组不能合算成一个准确率。

[验收报告](FINAL_REPORT.md)核对了 13 项正式计算和 2 项候选计分检查。报告里的 35,680 个单元含同一批词的多种测量。读一个数字时，先确认它回答哪个问题。

| 要回答的问题 | 查什么 |
|---|---|
| 模型更偏好哪个候选？ | [配对比较](analysis/README_ZH.md)给完整候选计分，用每个词元的平均对数概率减轻长度差异。 |
| 模型真正写了什么？ | [字面匹配统计](summaries/freegen_literal_v2.json)看首行是否和候选一致。其他译法要结合原句另看。 |
| 换掉内部状态后怎样了？ | [ace 案例](interpretability/README_ZH.md)展示了为什么分差恢复了 100%，日常候选仍可能领先。 |

### 报告、设计和执行进度

[FINAL_REPORT.md](FINAL_REPORT.md) · [REPORT.md](REPORT.md) · [frozen](frozen) · [plan.json](plan.json) · [status.json](status.json)

### 汇总、重算与校验依据

[analysis](analysis/README_ZH.md) · [evidence](evidence/README_ZH.md) · [interpretability](interpretability/README_ZH.md) · [saved_wordlevel_rejudged](saved_wordlevel_rejudged/README_ZH.md) · [summaries](summaries/README_ZH.md)

### 标注来源的 14B Instruct 回答

[freegen_14bi_combined_view.literal-v2.jsonl](freegen_14bi_combined_view.literal-v2.jsonl)

### 各模型候选分数与少量输入上的对照

[score-05b-v1.jsonl](score-05b-v1.jsonl) · [score-05b-v1.run.json](score-05b-v1.run.json) · [score-14b-v1.jsonl](score-14b-v1.jsonl) · [score-14b-v1.run.json](score-14b-v1.run.json) · [score-15b-v1.jsonl](score-15b-v1.jsonl) · [score-15b-v1.run.json](score-15b-v1.run.json) · [score-7b-v1.jsonl](score-7b-v1.jsonl) · [score-7b-v1.run.json](score-7b-v1.run.json) · [score-smoke-candidate.jsonl](score-smoke-candidate.jsonl) · [score-smoke-candidate.run.json](score-smoke-candidate.run.json) · [wordlevel_completion-score-smoke-reference.jsonl](wordlevel_completion-score-smoke-reference.jsonl) · [wordlevel_completion-score-smoke-reference.run.json](wordlevel_completion-score-smoke-reference.run.json)

### 生成、核验程序及运行日志

[code](code/README_ZH.md) · [finalize.py](finalize.py) · [logs](logs/README_ZH.md) · [rejudge_saved_wordlevel.py](rejudge_saved_wordlevel.py) · [verify_results.py](verify_results.py)
