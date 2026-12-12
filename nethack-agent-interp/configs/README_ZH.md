# 方向预试为什么停在八题？

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

预试先检查工具能不能正常提交方向，再看方向对不对。8 次提交都合规，5 次选对方向，但只有一对镜像图两边都对。按原计划停在这里，没有继续做交接题。[查看回答](../runs/2026-12-12_qwen35_4b_mirror_01/README_ZH.md)

## 当时的设置和停止规则

[pilot.json](pilot.json) 保留运行前的设计。本轮已用 dsh 原生模块跑通独立 Agent，使用本地进程管道，无需启动端口或修改默认配置。以下是预试时制定的规则。只用本机已有的 [Qwen3.5-4B MLX 4-bit](https://huggingface.co/mlx-community/Qwen3.5-4B-MLX-4bit/tree/main)。权重从 `LOCAL_MODEL_ROOT`（默认 `~/Models`）下按相对路径解析。用隔离的 dsh Agent，只走本机通信，禁止云端回退。运行前核对服务实际加载的版本、聊天模板、关闭思考的设置及工具解析，无法确认就停止。

1. [方向题](../data/cases/directions.jsonl)每题清空上下文，只提供题面和 `propose_action` 工具。隐藏题号、答案、文件系统及其他工具。只收第一次提议，不操作游戏。漏调或格式错计失败。要求 8/8 次合法，且至少 3/4 对镜像题两边都对。
2. 通过后才读[交接案例](../data/cases/README_ZH.md)。每份独立上下文，关闭工具，只收一条文本命令。四条仅供观察，不算正确率。
3. 新批次保存完整输入和工具定义、首条回复、解析动作或错误、权重版本、模板、采样配置及框架版本。未通过先排查工具和提示。确认问题仍可复现，才考虑同系列 [9B](https://huggingface.co/Qwen/Qwen3.5-9B)。

[Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) 采用稀疏激活，[MLX 4-bit 发布目录](https://huggingface.co/mlx-community/Qwen4-35B-A3B-4bit/tree/main)约 32.2 GB。文件大小与运行峰值内存是两个量。当前没有大模型对比计划。
