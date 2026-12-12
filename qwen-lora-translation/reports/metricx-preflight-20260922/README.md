# Could MetricX score long translations in full?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

22 September 2026. We constructed a repetitive translation that alone took 543 COMET tokens. With the MetricX tokenizer, the complete source, translation, reference and end marker took 786 tokens. The scorer read the entire input. The tokenizers differ, so subtracting the lengths would be misleading.

The [runtime results](runtime-result.json) record 34 checks. On eight training items, cutting the translation in half, repeating it three times or substituting unrelated text each worsened all eight scores. CPU scores matched before and after correcting decoder input placement. CPU and MPS differed by at most 0.000001907. BF16 weights were cast to FP32 for scoring. MPS driver allocation was about 5.36 GB.

These checks cover truncation and conspicuous errors. They cannot recover the original lost candidate or establish sensitivity to every semantic error. Next came [reward calculation checks](../metricx-reward-gate-20260922/README.md). Diagnostic texts and individual scores stay local.

## Supporting files

[check_metricx_coverage.py](check_metricx_coverage.py) · [check_metricx_runtime.py](check_metricx_runtime.py) · [coverage.json](coverage.json) · [device-parity.json](device-parity.json) · [device_patch.json](device_patch.json) · [metricx_models_device.py](metricx_models_device.py) · [metricx_models_official.py](metricx_models_official.py) · [runtime-started.json](runtime-started.json) · [verification-manifest.json](verification-manifest.json)

[Back to reports](../README.md)
