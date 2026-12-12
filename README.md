# LLM Experiments · Behavior & Interpretability

English | [中文](.project/README_ZH.md)

<!-- directory-readme: v1 -->

[Find an experiment by article or question](.project/docs/reading-guide.md) · [File catalog](.project/docs/file-catalog.md)

**What makes a language model change its answer?** We vary prompts, intervene on internal activations and compare fine-tuned checkpoints. We track how changes in token scores translate into words, actions and task outcomes.

## Two experiments to start with

### [NetHack · Does the agent follow the goal or the directions in the prompt?](nethack-agent-interp/README.md)

In one room, one target was north and the other south. When the prompt said “x increases to the east,” Qwen3.5-4B went east for both targets. When it said “x decreases to the west,” the model went west for both. The two statements describe the same coordinate system.

Across 24 rooms, rewording the coordinate rule changed the first move in **47 of 48** comparisons. Switching the requested target changed it in **5 of 48**. The study also checks whether the agent reached the target within two moves.

### [Translation · Can four identical answers hide a close call?](term-sense-interp/README.md)

*Sandals violate the restaurant’s dress code.* Asked to translate just *code*, Qwen2.5-7B answered 规定 (rule) four times. 代码 (computer code) ranked second each time. With six new sets of examples, it won twice.

For 339 sentences, the model gave the same translation on all four initial prompts. We ranked those sentences by the average gap between the top two scores for the first translation token. The 85 smallest gaps flagged **13 of the 14 sentences** whose first token changed under three new sets of game examples. The study measured stability and left translation quality unscored.

## Research areas

| Study | What changes | What we measure |
|---|---|---|
| [Agent decisions](nethack-agent-interp/README.md) | Target, map, coordinate wording and activations | Direction scores, first moves and arrival |
| [Word sense](term-sense-interp/README.md) | Sentence context and examples | First-token scores and complete translations |
| [Repetition](repetition-mechanism/README.md) | Prompt structure, attention and feed-forward activations | Repeated sequences and when generation stops |
| [Residual stream](translation_norm_intervention/README.md) | Vector length or direction at a specific layer and token | Candidate scores, generated text and later activations |
| [Fine-tuning](qwen-lora-translation/README.md) | LoRA training data and objectives | Translation scores across evaluation sets |

## Reproduce a result

With Python and NumPy, rerun the translation analysis from the repository root using the saved outputs. The script checks file hashes before recomputing the results. No model weights are required.

```sh
python3 -B term-sense-interp/results/runner_up_20261212/reproduce.py
```

[Experiment index (中文)](.project/docs/实验索引.md) · [Public data and redactions](.project/docs/公开范围.md) · [Local-only files](.project/artifacts/README.md)

<details>
<summary>Check repository integrity</summary>

Run with Git and Python 3.10 or later. These checks cover file integrity, Python syntax and navigation. They do not run inference.

```sh
python3 -B -m unittest discover -s .project/tests -v
python3 -B .project/scripts/check_repo.py
```

</details>
