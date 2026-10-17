# MetricX coverage and scorer checks

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The approved MetricX checkpoint and supporting files are downloaded with pinned revisions and verified hashes. All 34 runtime diagnostics passed. The device-only patch exactly preserved official CPU scores; maximum CPU/MPS difference was 1.907e-6. The bf16 checkpoint was evaluated in float32, using about5.36GB MPS driver memory. A complete candidate of543COMET tokens was scored using785MetricX model-input tokens (786includingEOS), without truncation. All8pairs in each omission/repetition/unrelated diagnostic had worse scores, but this is a narrow functional check, not a general metric-quality certification. The original lost failure candidate was not reproduced. No new formal GRPO reward or training has been activated.

- `__pycache__`
- `check_metricx_coverage.py`
- `check_metricx_runtime.py`
- `coverage-details.json`
- `coverage.json`
- `device-parity.json`
- `device_patch.json`
- `diagnostic-cases.local.json`
- `diagnostic-scores.local.jsonl`
- `metricx_models_device.py`
- `metricx_models_official.py`
- `runtime-result.json`
- `runtime-started.json`

[Parent](../README.md)
