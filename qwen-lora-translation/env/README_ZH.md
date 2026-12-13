# 训练和评分分别用了哪些环境？

[English](README.md) | 中文 · [游戏翻译微调](../README_ZH.md) / `env/`

<!-- directory-readme: v1 -->

先确定是哪一次运行。首轮监督微调用 MLX-VLM 0.7.1 和 MLX 0.32.2，确切版本见[首轮依赖快照](../runs/2026-09-22_sft_01/inputs/environment.lock.txt)。`requirements-train.in` 记录的是当时考虑过的 MLX-LM 方案，直接按它安装无法还原这次运行。

COMET 在单独的 Python 3.12.13 环境运行，使用 PyTorch 2.14.0、COMET 2.2.7 和 SacreBLEU 2.6.0。为兼容 torchmetrics 0.10.3 的 `pkg_resources` 导入，setuptools 固定为 80.9.0。MetricX 另建环境，通过 `.pth` 复用部分评分依赖。以下清单记录软件版本，模型文件另见[资源说明](../resources/README_ZH.md)。

- [requirements-train.in](requirements-train.in) — 早期训练环境备选方案
- [requirements-eval.in](requirements-eval.in) — 评分程序的直接依赖
- [evaluation-20260922.lock.txt](evaluation-20260922.lock.txt) — COMET 和文本指标的已安装版本
- [metricx-20260922.lock.txt](metricx-20260922.lock.txt) — MetricX 评分环境版本
