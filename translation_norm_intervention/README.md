# Residual-norm intervention in translation

English | [中文](README_ZH.md)

Scale one source-token residual vector once, before a decoder block's input normalization. Compare candidate log probabilities, generated word forms, stopping and downstream geometry separately.

First study completed: [interpreted results](runs/2026-10-17_radial_marked_cpu_fp32_03/analysis_v2/INTERPRETATION.md), [statistics and figures](runs/2026-10-17_radial_marked_cpu_fp32_03/analysis_v2/README.md). The task-qualified 1.5B CPU FP32 run has 60 synthetic cases, 1,782 design records and a passing independent numerical/design audit. Target scaling changed 7/24 or 8/24 held-out outputs; consistent semantic improvement is not established. Original task-form failures and failed 7B attempts remain separate.

Completed extensions: [joint results](extension_reports/2026-10-17/README.md). The fixed-condition 7B replication, 1.5B sentence task and norm/direction restoration completed 1,620 condition records and passed numerical/design audits. The 7B full grid was not run. Restoration effects depend on position; no consistent quality gain was established.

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

## Extension workflow

New batches are separate from the completed first study. Their completed status is recorded under [runs](runs/README.md): fixed-condition 7B replication, full-sentence task transfer and norm/direction restoration. The two conditions come from the earlier 1.5B exploration; the same exposed synthetic cases are reused, without a new independent-test claim.

| Direct file | Purpose |
|---|---|
| [streaming_cpu.py](streaming_cpu.py) | Original BF16 large-weight storage with per-operation FP32 casts; 1.5B parity with ordinary FP32 loading; separate 7B numerical gates |
| [restoration.py](restoration.py) | Single-position post-block norm, direction or complete restoration during prefill |
| [extension_support.py](extension_support.py) | Frozen inventories, incremental evidence and lifecycle manifests |
| [prepare_extensions.py](prepare_extensions.py) | Prepare separate frozen batches and retokenize the sentence task |
| [run_extensions.py](run_extensions.py) | Task qualification, original numerical gates and fixed-condition runs |
| [audit_extensions.py](audit_extensions.py) | Independent design, tokenizer, first-logit, cache and restoration-geometry audit |
| [analyze_extensions.py](analyze_extensions.py) | Descriptive tables, figures and output-review export |
| [validate_loader.py](validate_loader.py) | Actual 1.5B FP32 loader equivalence comparison |
| [test_extensions.py](test_extensions.py) | Six geometry, arithmetic-equivalence and hook-lifetime controls |
| [replay_donors.py](replay_donors.py), [prepare_donor_replay.py](prepare_donor_replay.py) | Independent 60-case clean-donor replay with parent raw-file identities |
| [donor_replay_plan_20261017.json](donor_replay_plan_20261017.json) | Replay plan committed before parent restoration inference |
| [extension_reports/](extension_reports/README.md) | Joint interpretation, supplementary audit, selected cases and reproducible summaries |
