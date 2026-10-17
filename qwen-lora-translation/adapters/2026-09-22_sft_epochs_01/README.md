# 2026-09-22_sft_epochs_01

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

All four pure-SFT epochs are complete. Each epoch directory contains `adapters.safetensors`, `adapter_config.json` and the matching `optimizer.safetensors`: epoch 1 at step 1006, epoch 2 at 2012, epoch 3 at 3018 and epoch 4 at 4024.

`selection.json` selects `epoch-01-step-1006` under the predeclared lowest epoch-end validation-loss rule. The epoch-1 adapter exactly matches the original B adapter; this run additionally preserves its Adam state. Fresh-model reload and base-weight integrity checks passed. All four checkpoints are retained, including those with worse validation results. See the [report](../../reports/sft-epochs-2026-09-22/README.md).
