# Training and evaluation environments

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

SFT used the existing MLX-VLM 0.7.1 / MLX 0.32.2 environment without modifying it. Each run freezes exact dependencies and source. Evaluation uses this project's isolated `.venv-eval`, Python 3.12.13, COMET 2.2.7, SacreBLEU 2.6.0 and PyTorch 2.14.0. Verified PyTorch distribution files were copied from another local Python 3.12 environment; remaining dependencies were installed separately. Setuptools is pinned to 80.9.0 for torchmetrics 0.10.3's pkg_resources import.

- [requirements-train.in](requirements-train.in): historical MLX-LM alternative, not the actual training environment.
- [requirements-eval.in](requirements-eval.in): direct evaluation dependencies.
- [evaluation-20260922.lock.txt](evaluation-20260922.lock.txt): complete installed versions, also snapshotted per scoring run.

COMET and encoder configuration/tokenizer remain under local Models/metrics; checksums are in [resources](../resources/README.md). Prefer the frozen code and environment within a completed run for reproduction. [Parent](../README.md)

MetricX uses a separate .venv-metricx overlay which reuses .venv-eval packages read-only via a .pth file. No shared package is changed. The current packages include Torch2.14.0, Transformers4.57.6 and SentencePiece0.2.2; runtime checks are recorded separately.

- [metricx-20260922.lock.txt](metricx-20260922.lock.txt)
