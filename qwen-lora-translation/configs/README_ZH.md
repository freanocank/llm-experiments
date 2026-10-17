# 配置提案

[English](README.md) | 中文

<!-- directory-readme: v1 -->

真实数据与 SFT 设置已冻结。实际 SFT 配置见[运行快照](../runs/2026-09-22_sft_01/inputs/config.json)，由 run_ek2_sft.py 执行；YAML 是未采用的历史提案。GRPO 与正式评测参数仍待补齐。

- [experiment.json](experiment.json) — 研究问题、模型身份与成对生成设置
- [mlx_lora.proposed.yaml](mlx_lora.proposed.yaml) — MLX LoRA 草案；null 字段待确定
- [evaluation.json](evaluation.json) — 指标定义、失败统计及盲评方案
- [dataset.schema.json](dataset.schema.json) — 项目翻译条目的标准字段
- [comparison_arms.json](comparison_arms.json) — 六系统×两种资料条件的正式矩阵入口，含条件 ID 与预先声明的比较；尚未执行
- [grpo.proposed.json](grpo.proposed.json) — EAMT 方法来源、独立 GRPO 分支与论文固定权重；后端及运行参数待确定
- [real_project.proposed.json](real_project.proposed.json) — 本轮启用的 ParaTranz 5600 真实语料方案，自动标注筛选和分集已完成；SFT 运行环境已验证

- [curated_dataset.schema.json](curated_dataset.schema.json) — 带原始来源和自动标注的真实记录规范；SFT 读取独立的 messages 导出

[上一级](../README_ZH.md)

- [grpo_20260922.json](grpo_20260922.json) — 实际GRPO技术试验设置；首次概率一致性门槛未通过，正式训练尚未执行。
- [sft_epochs_20260922.json](sft_epochs_20260922.json) — 用户新增的1／2／3／4轮纯SFT对照，正式执行前冻结。

- [sft_ablation_20260922.json](sft_ablation_20260922.json) — 执行前冻结的rank与学习率对照。

- [grpo_20260922_v2.json](grpo_20260922_v2.json) — FP32张量协议；保留正式尝试失败记录.

- [grpo_20260922_v3.json](grpo_20260922_v3.json) — 完整FP32矩阵算术与独立进程原精度评测.

- [final_evaluation_20260922.json](final_evaluation_20260922.json)
- [final_evaluation_20260922_v2.json](final_evaluation_20260922_v2.json)
- [grpo_20260922_v4.json](grpo_20260922_v4.json)

- [sft_factorial_20260922.json](sft_factorial_20260922.json)

- [grpo_20260922_v5_metricx.json](grpo_20260922_v5_metricx.json)

- [sft_expanded_20260923.json](sft_expanded_20260923.json)

- [sft_expanded_lr2p5e6_20260923.json](sft_expanded_lr2p5e6_20260923.json) — 已冻结但尚未启动的扩大语料学习率减半单变量组，等现有续训完成后再决定运行。
