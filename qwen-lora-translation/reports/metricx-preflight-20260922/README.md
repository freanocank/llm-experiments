# Could MetricX score long translations in full?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

On 22 September 2026 we built a deliberately repetitive translation to see whether MetricX would read it all. It did. The translation alone took 543 tokens under COMET. MetricX used 786 tokens for the source, translation, reference and end marker together. The two systems split text into tokens differently and counted different parts of the input.

## Would obvious errors hurt the score?

For each of eight training examples, we tried three edits. We cut the translation in half, repeated it three times or replaced it with unrelated text. Each edit made the score worse on all eight examples. We used a constructed example because the original overlong translation was no longer available.

## Did the device affect the result?

The [34 runtime checks](runtime-result.json) included a comparison of the CPU and the Mac GPU (MPS). Their scores differed by at most 0.000001907. Correcting the placement of the decoder input left CPU scores unchanged. We converted BF16 weights to FP32 for scoring. The MPS driver allocated about 5.36 GB.

The next test checked [how we calculated the training reward](../metricx-reward-gate-20260922/README.md). The diagnostic texts and individual scores remain local.

## Supporting files

[check_metricx_coverage.py](check_metricx_coverage.py) · [check_metricx_runtime.py](check_metricx_runtime.py) · [coverage.json](coverage.json) · [device-parity.json](device-parity.json) · [device_patch.json](device_patch.json) · [metricx_models_device.py](metricx_models_device.py) · [metricx_models_official.py](metricx_models_official.py) · [runtime-started.json](runtime-started.json) · [verification-manifest.json](verification-manifest.json)

[Back to reports](../README.md)
