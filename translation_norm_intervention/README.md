# Can doubling one vector change a translation?

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

*The sweet brown fruit sold at the market was a date.* Qwen2.5-1.5B-Instruct translated the fruit as 枣 (*date*). With the same sentence and prompt, doubling one vector at the word *date* changed the fruit to 苹果 (*apple*). [Compare the saved translations](extension_reports/2026-10-17/selected-case-review.csv).

Each layer passes a list of numbers, the residual vector, to the next layer at each position. We multiply that vector by a positive number once, at one input position. Its length changes immediately. Its direction can change later as the model continues to process the sentence.

## How often did the text change?

Each cell counts outputs that differed from the same model's unmodified response on 24 sentences. Layers are numbered from zero. A single changed character counts.

| Task, scaling the target word | Layer 7 × 0.5 | Layer 3 × 2 | What to watch for |
|---|---:|---:|---|
| [1.5B, marked word](runs/2026-10-17_radial_marked_cpu_fp32_03/README.md) | 8/24 | 7/24 | We chose the settings on 36 other sentences before testing these 24. |
| [7B, marked word](runs/2026-10-17_7b_fixed_transfer_01/README.md) | 1/24 | 1/24 | Both changes rephrased a sense of *palm*. |
| [1.5B, full sentence](runs/2026-10-17_sentence_transfer_01/README.md) | 14/24 | 11/24 | Changes included paraphrases and the fruit error above. |

The follow-ups reuse the same sentences. Full sentences give the model more places to make a change. These counts cannot rank translation quality. There was no independent blind human review.

## Follow a result back to the data

- [Restoring the original vector](runs/2026-10-17_geometry_restoration_01/README.md) can bring back a wrong answer. Asked for just *date*, the model originally returned 葡萄 (*grape*). The [three follow-ups](extension_reports/README.md) compare different places to restore a vector.
- [Seven runs](runs/README.md) include interruptions, failed numerical checks and responses in the wrong language. [Twelve diagnostics](diagnostics/README.md) explain why the prompt and computing setup changed.
- The [artifact register](../.project/artifacts/local-artifacts.json) identifies arrays held locally. The per-sentence outputs and tables are public.

<details>
<summary>Find scripts and inputs by experimental step</summary>

| Files | Purpose |
| --- | --- |
| [experiment_spec.md](experiment_spec.md) | Original design and stopping rules |
| [starter_cases.jsonl](starter_cases.jsonl) · [fresh_validation_groups.json](fresh_validation_groups.json) | Six initial examples and 24 later validation sentences |
| [prepare_run.py](prepare_run.py) · [prepare_marked_run.py](prepare_marked_run.py) · [case_alignment.py](case_alignment.py) | Split examples and locate the marked word after tokenization |
| [prompt_taskability.py](prompt_taskability.py) · [test_taskability_gate.py](test_taskability_gate.py) | Check the required short Chinese answer format |
| [radial_intervention.py](radial_intervention.py) · [model_ops.py](model_ops.py) · [trace_ops.py](trace_ops.py) | Scale vectors, score candidates and record intermediate values |
| [run_experiment.py](run_experiment.py) · [diagnose_cache.py](diagnose_cache.py) | Run the initial experiment and compare cached and full computation |
| [capture_mechanism.py](capture_mechanism.py) | Record vectors and attention caches for a single example |
| [validate_run.py](validate_run.py) · [analyze_run.py](analyze_run.py) · [plot_run.py](plot_run.py) | Validate stored results, compare pairs and plot them |
| [test_radial_intervention.py](test_radial_intervention.py) · [test_run_persistence.py](test_run_persistence.py) | Test intervention sites, repeated calls and persistence on failure |
| [streaming_cpu.py](streaming_cpu.py) · [validate_loader.py](validate_loader.py) | Check whether loading weights with less memory changes outputs |
| [prepare_extensions.py](prepare_extensions.py) · [run_extensions.py](run_extensions.py) · [extension_support.py](extension_support.py) | Prepare and run follow-ups, recording settings and each output |
| [restoration.py](restoration.py) · [test_extensions.py](test_extensions.py) | Restore length, direction or both and test the scope of each change |
| [prepare_donor_replay.py](prepare_donor_replay.py) · [replay_donors.py](replay_donors.py) · [donor_replay_plan_20261017.json](donor_replay_plan_20261017.json) | Recompute original vectors and check each replacement against the plan |
| [audit_extensions.py](audit_extensions.py) · [analyze_extensions.py](analyze_extensions.py) | Check token positions and values, then export results and figures |

</details>
