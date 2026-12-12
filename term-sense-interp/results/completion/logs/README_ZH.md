# 追查某项补测的运行过程

[English](README.md) | 中文 · [返回上一级](../README_ZH.md)

<!-- directory-readme: v1 -->

用[验收报告](../FINAL_REPORT.md)中的任务名找同名日志。14bi 的 smoke 试跑只检查了两个输入。要查缺失的 1,353 条回答如何补齐，读 missing1353。

### 14B Instruct 试跑与正式补测

[14bi-missing1353-v1.log](14bi-missing1353-v1.log) · [14bi-smoke-v1.log](14bi-smoke-v1.log)

### 各模型的读数和内部替换

[completion-05bi-fields-v1.log](completion-05bi-fields-v1.log) · [completion-14b-lens-v1.log](completion-14b-lens-v1.log) · [completion-14bi-fields-v1.log](completion-14bi-fields-v1.log) · [completion-15b-patch-v2.log](completion-15b-patch-v2.log) · [completion-15bi-fields-v1.log](completion-15bi-fields-v1.log) · [completion-7b-lens-v1.log](completion-7b-lens-v1.log) · [completion-7b-patch-v2.log](completion-7b-patch-v2.log) · [completion-7bi-fields-v1.log](completion-7bi-fields-v1.log)

### 候选计分

[score-05b-v1.log](score-05b-v1.log) · [score-14b-v1.log](score-14b-v1.log) · [score-15b-v1.log](score-15b-v1.log) · [score-7b-v1.log](score-7b-v1.log) · [score-smoke-candidate.log](score-smoke-candidate.log) · [score-smoke-reference.log](score-smoke-reference.log)

### 调度与验收

[finalize.log](finalize.log) · [report.log](report.log) · [supervisor.log](supervisor.log) · [tests.log](tests.log)
