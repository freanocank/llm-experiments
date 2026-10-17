# 2026-09-22_sft_epochs_01

[English](README.md) | 中文

<!-- directory-readme: v1 -->

四轮纯SFT已全部完成。每个epoch子目录保存`adapters.safetensors`、`adapter_config.json`与对应的`optimizer.safetensors`：第1轮1006步、第2轮2012步、第3轮3018步、第4轮4024步。

`selection.json`按事前“轮末valid loss最低”规则选中`epoch-01-step-1006`。第1轮adapter与原B逐张量及文件哈希相同，并额外保留对应Adam状态；新模型重载和基座完整性检查通过。四份checkpoint全部保留，包括验证表现下降的轮次。详见[结果报告](../../reports/sft-epochs-2026-09-22/README_ZH.md)。
