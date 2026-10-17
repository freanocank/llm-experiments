# Residual-norm intervention in translation

English | [中文](README_ZH.md)

Scale one source-token residual vector once, before a decoder block's input normalization. Compare candidate log probabilities, generated word forms, stopping and downstream geometry separately.

Completed: [interpreted results](runs/2026-10-17_radial_marked_cpu_fp32_03/analysis_v2/INTERPRETATION.md), [statistics and figures](runs/2026-10-17_radial_marked_cpu_fp32_03/analysis_v2/README.md). The task-qualified 1.5B CPU FP32 run has 60 synthetic cases, 1,782 design records and a passing independent numerical/design audit. Target scaling changed 7/24 or 8/24 held-out outputs; consistent semantic improvement is not established. Original task-form failures and failed 7B attempts remain separate.

| Direct child | Purpose |
|---|---|
| [experiment_spec.md](experiment_spec.md) | Original design and limits; frozen copies keep their original bytes |
| [starter_cases.jsonl](starter_cases.jsonl) | Original six aligned starter examples |
| [radial_intervention.py](radial_intervention.py) | Single-position, one-shot positive radial hook |
| [prepare_marked_run.py](prepare_marked_run.py), [case_alignment.py](case_alignment.py) | Revised prompt, fresh held-out cases and one-token alignment |
| [prompt_taskability.py](prompt_taskability.py) | Exploration-only prompt development; failed automatic rule retained |
| [fresh_validation_groups.json](fresh_validation_groups.json) | Twenty-four new synthetic held-out sentences, frozen before generation |
| [test_taskability_gate.py](test_taskability_gate.py) | Two tests ensuring form qualification does not filter senses |
| [capture_mechanism.py](capture_mechanism.py) | Fixed-case full module vectors and layerwise KV measurements |
| [prepare_run.py](prepare_run.py) | Synthetic cases, token alignment, fixed split and scan protocol |
| [model_ops.py](model_ops.py) | Offline inference, complete candidate scores and independent KV branches |
| [trace_ops.py](trace_ops.py) | Module snapshots and identical-prefix cache probes |
| [run_experiment.py](run_experiment.py) | Gated smoke, exploration-only selection and held-out position controls |
| [diagnose_cache.py](diagnose_cache.py) | Bounded numerical-precision diagnostics |
| [validate_run.py](validate_run.py) | Independent model-free design, arithmetic and saved-logit verification |
| [analyze_run.py](analyze_run.py), [plot_run.py](plot_run.py) | Descriptive paired summaries and standalone scientific figures |
| [test_radial_intervention.py](test_radial_intervention.py), [test_run_persistence.py](test_run_persistence.py) | Fourteen tensor, hook and failure-persistence checks |
| [runs/](runs/README.md) | Separate complete, failed or interrupted execution batches |
| [diagnostics/](diagnostics/README.md) | Precision/loading/task diagnostics and fixed mechanism companions |

The dataset and accepted-form labels are not human-certified gold. A change in candidate margin is not by itself a semantic improvement. Large full-logit arrays stay local with hashes in the repository attachment index.
