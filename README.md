# LLM Translation Lab

English | [中文](.project/README_ZH.md)

<!-- directory-readme: v1 -->

How do language models choose a translation when the same English word has different meanings in games and everyday conversation? This repository collects controlled English-to-Chinese translation experiments, from changes in the prompt to changes inside the model.

Given “The monitor collected homework before the lesson began,” Qwen2.5-7B translated *monitor* as 班长 (class monitor) in four early prompts. With two new sets of gaming examples it produced 监考员 (exam invigilator) and 监工 (overseer). A test comparing only 班长 and 显示器 (display) missed both changes.

## Research

| Experiment | What changes | What is measured |
|---|---|---|
| [Game-term senses](term-sense-interp/README.md) | Sentence context, demonstrations and access to contextual cues | Translations, candidate scores and the first generated token. The latest study tests forecasts on 60 new words. |
| [Repetition and stopping](repetition-mechanism/README.md) | Prompt format, example count, feed-forward activations and attention | When a model repeats a translation, continues generating or stops. Behavioral comparisons and mechanism tests have separate records. |
| [Residual-stream interventions](translation_norm_intervention/README.md) | The length or direction of a hidden-state vector at a selected token position | Word choice, sentence translations and later activations in 1.5B and 7B models. Effects depended on position. |
| [Qwen translation fine-tuning](qwen-lora-translation/README.md) | Project-specific LoRA training, data selection and reward objectives | The fixed Seed44 checkpoint led the 100-item challenge on automatic metrics and trailed DeepSeek on the earlier 300-item set. |

The latest word-sense test recorded **one competing-list match in 740 held-out gaming outputs**. That leaves too few events to establish reliable error prediction. A list match alone cannot determine whether a translation is correct.

## Reading and checking the evidence

Follow a project link for its protocols, run records, figures and limitations. The [experiment index](.project/docs/实验索引.md) lists individual studies in Chinese. The public history uses redacted paths and a [fingerprint ledger](.project/evidence/public-redactions.json). Weights, large tensors, private corpus exports and reviewer materials stay local. See [attachment availability](.project/artifacts/README.md).

From the repository root, use Python 3.10+ and Git to check the public files without loading models.

```sh
python3 -B -m unittest discover -s .project/tests -v
python3 -B .project/scripts/check_repo.py
```

These checks cover file integrity, code syntax and navigation. Full numerical reproduction requires the dependencies and inputs documented by each study.
