# 2026-09-22_sft_rank16_01

[English](README.md) | 中文

<!-- directory-readme: v1 -->

相同一轮训练预算的参数对照。step-0250／0500／0750／1000／1006分别保存adapter权重、adapter_config.json与对应Adam张量。事前固定step-1006作为翻译比较节点；重载及全部200条验证生成通过后才写selection.json。原B及GRPO初始化保持不变。
