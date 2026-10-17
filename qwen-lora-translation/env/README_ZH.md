# 训练与评测环境

[English](README.md) | 中文

<!-- directory-readme: v1 -->

SFT使用现有MLX-VLM 0.7.1／MLX 0.32.2环境，未修改共享环境。各批次保存准确依赖及源码。评测另建本项目`.venv-eval`，Python 3.12.13；COMET 2.2.7、SacreBLEU 2.6.0、PyTorch 2.14.0。PyTorch从本机另一个Python 3.12环境复制已验证的发行包文件，其余依赖在隔离环境安装。setuptools固定80.9.0以兼容torchmetrics 0.10.3的pkg_resources导入。

- [requirements-train.in](requirements-train.in)：历史MLX-LM备选方案，不是实际训练环境。
- [requirements-eval.in](requirements-eval.in)：本轮评测直接依赖。
- [evaluation-20260922.lock.txt](evaluation-20260922.lock.txt)：实际完整版本清单；每次评分也单独快照。

COMET权重、配置及分词器留在本机Models/metrics，资源哈希见[resources](../resources/README_ZH.md)。从已完成批次复现时优先使用其inputs内的代码和环境快照。[上一级](../README_ZH.md)

MetricX使用独立.venv-metricx覆盖环境，通过.pth只读复用.venv-eval依赖，不修改原评分环境。目前为Torch2.14.0、Transformers4.57.6、SentencePiece0.2.2；下载版本与哈希另留收据，下载完成与评分验证分别记录。

- [metricx-20260922.lock.txt](metricx-20260922.lock.txt)
