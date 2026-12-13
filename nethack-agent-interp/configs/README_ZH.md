# 方向预试为什么停在八题？

[English](README.md) | [中文](README_ZH.md) · [NetHack](../README_ZH.md) / `configs/`

<!-- directory-readme: v1 -->

八张图两两互为镜像。模型八次都提交了有效方向，答对五张，但只有一对图两边都答对。原计划要求至少答对三对，所以测试停在这里。[查看回答](../runs/2026-12-12_qwen35_4b_mirror_01/README_ZH.md)

## 当时的设置和停止规则

[试验方案](pilot.json)用的是本地 [Qwen3.5-4B MLX 4-bit](https://huggingface.co/mlx-community/Qwen3.5-4B-MLX-4bit/tree/main)。dsh 通过本机进程管道与模型通信，权重从 `LOCAL_MODEL_ROOT`（默认 `~/Models`）读取。试验开始前核对模型版本、聊天模板、工具解析和关闭思考的设置，不切换到云端。

1. 每道[方向题](../data/cases/directions.jsonl)都从空白对话开始。模型只看到地图、问题和 `propose_action` 工具。只计第一次提议，不把动作送进游戏。漏调工具或格式错误都算失败。
2. 八次提议都有效、至少三对图全部答对，才进入[交接测试](../data/cases/README_ZH.md)。原计划让模型看四个场景，分别在关闭工具的情况下写一条命令，用于比较它会怎样行动。
3. 每批记录完整输入、工具定义、第一次回复、解析出的动作或报错，以及模型、模板、采样设置和框架版本。

[9B](https://huggingface.co/Qwen/Qwen3.5-9B) 和 [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) 是当时考虑过的备选模型。这里的八题只测了 4B。35B 模型采用稀疏激活，[MLX 4-bit 版](https://huggingface.co/mlx-community/Qwen4-35B-A3B-4bit/tree/main)的文件约 32.2 GB，运行峰值内存要另测。
