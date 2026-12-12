# Which environments trained and scored the model?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Identify the run first. The initial supervised run used MLX-VLM 0.7.1 and MLX 0.32.2. Its [environment snapshot](../runs/2026-09-22_sft_01/inputs/environment.lock.txt) records the installed versions. The earlier MLX-LM proposal in `requirements-train.in` cannot reconstruct that run.

COMET used a separate Python 3.12.13 environment with PyTorch 2.14.0, COMET 2.2.7 and SacreBLEU 2.6.0. The setuptools pin at 80.9.0 supported the `pkg_resources` import in torchmetrics 0.10.3. MetricX ran separately and reused some evaluation dependencies via `.pth`. See the [resource guide](../resources/README.md) for model files.

- [requirements-train.in](requirements-train.in) — Early training environment proposal
- [requirements-eval.in](requirements-eval.in) — Direct evaluation dependencies
- [evaluation-20260922.lock.txt](evaluation-20260922.lock.txt) — Installed versions for COMET and text metrics
- [metricx-20260922.lock.txt](metricx-20260922.lock.txt) — MetricX environment versions

[Back to the translation study](../README.md)
