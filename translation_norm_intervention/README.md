# Can doubling one vector change a translation?

[English](README.md) | [中文](README_ZH.md) · [Repository home](../README.md) · `translation_norm_intervention/`

<!-- directory-readme: v1 -->

If we double the vector for one word inside the model and leave the input alone, how often does the translation change?

**At layer 3 of Qwen2.5-1.5B-Instruct, 11 of 24 sentence translations changed.** When we asked for just the marked word in the same sentences, 7 of 24 answers changed. Some changes were paraphrases. Others replaced one fruit with another.

## Project directory

- [`extension_reports/`](extension_reports/README.md)  **Compare translations** across two model sizes, two tasks and different ways of restoring a vector.
- [`runs/`](runs/README.md)  **Find individual responses** from four studies and see why we set aside three earlier attempts.
- [`diagnostics/`](diagnostics/README.md)  **Check the setup.** Twelve tests cover the wording of the prompt, numerical precision and the original vectors.

## When a date became an apple

*The sweet brown fruit sold at the market was a date.* Qwen2.5-1.5B-Instruct translated the fruit as 枣 (*date*). With the same sentence and prompt, doubling one vector at the word *date* changed the fruit to 苹果 (*apple*). [Compare the saved translations](extension_reports/2026-10-17/selected-case-review.csv).

The model represents each input token with a list of numbers called a **residual vector**. Think of the vector as an arrow with a length and a direction. At one layer, we multiply every number in the vector for *date* by two. That doubles its length and leaves its direction unchanged at that instant. The next calculation can change both.

Asking for the word alone gives us a different experiment. The model starts with 葡萄 (*grape*), switches to 日期 (*calendar date*) when we double the vector, and returns to *grape* when we [restore the original vector](runs/2026-10-17_geometry_restoration_01/README.md).

## How often did the text change?

We used the same 24 validation sentences in each row. For each one, we compared the model’s translation before and after scaling the vector at the target word. A single changed character counts. Layers are numbered from zero.

| Model and task | Halve at layer 7 | Double at layer 3 | What changed? |
|---|---:|---:|---|
| [1.5B, marked word](runs/2026-10-17_radial_marked_cpu_fp32_03/README.md) | 8/24 | 7/24 | We chose these settings on 36 other sentences before testing these 24. |
| [7B, marked word](runs/2026-10-17_7b_fixed_transfer_01/README.md) | 1/24 | 1/24 | Both changes rephrased a sense of *palm*. |
| [1.5B, full sentence](runs/2026-10-17_sentence_transfer_01/README.md) | 14/24 | 11/24 | Changes included paraphrases and the fruit error above. |

A full sentence offers more opportunities for a wording change. The count gives equal weight to a paraphrase and a mistranslation. The study had no blind human ratings.

The [artifact register](https://raw.githubusercontent.com/freanocank/llm-experiments/refs/heads/main/.project/artifacts/local-artifacts.json) ([file page](../.project/artifacts/local-artifacts.json)) lists arrays held locally. You can read the individual translations and summary tables in the repository.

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
