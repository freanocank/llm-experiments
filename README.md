# LLM Experiments · Behavior & Interpretability

English | [中文](.project/README_ZH.md)

<!-- directory-readme: v1 -->

[Find an experiment by article or question](.project/docs/reading-guide.md) · [File catalog](.project/docs/file-catalog.md)

**What makes a language model change its answer?** In these five projects we change one part of a prompt, adjust a value inside the model or train it on different examples. Then we look at what the model actually writes or does. Sometimes the scores move and the answer stays the same.

## Two experiments to start with

### [NetHack · Which way will the agent go?](nethack-agent-interp/README.md)

In room v00, one target is due north and the other due south. Tell Qwen3.5-4B that “x increases to the east” and it picks east for either target. Say “x decreases to the west” and it picks west for both. These two instructions, translated here from Chinese, describe the same coordinate system.

Across 24 rooms, rephrasing the rule changed the first move in **47 of 48** comparisons. Switching the target changed it in **5 of 48**. The follow-up studies ask whether a better first move gets the agent to the right square in two steps.

### [Translation · Can four identical answers hide a close call?](term-sense-interp/README.md)

*Sandals violate the restaurant’s dress code.* Asked to translate just *code*, Qwen2.5-7B answered 规定 (*rule*) four times. 代码 (*computer code*) came second each time. With six new sets of examples, 代码 won twice, once with gaming examples and once with everyday examples.

Could we tell in advance which answers might change? For 339 sentences, Qwen gave the same translation on all four initial prompts. The same first token won each time, with no ties. We ranked these sentences by the average gap between the top two scores at that step. The 85 closest calls included **13 of the 14 sentences** where the first token changed under three new sets of gaming examples.

Five other translations changed **after** the first token. For example, 种子 (*seed*) became 种子选手 (*seeded player*). We tracked when answers changed and left translation quality unscored.

## Explore all five projects

| Study | What changes | What we measure |
|---|---|---|
| [Agent decisions](nethack-agent-interp/README.md) | Target, map, coordinate wording and activations | Direction scores, first moves and arrival |
| [Word sense](term-sense-interp/README.md) | Sentence context and examples | First-token scores and complete translations |
| [Repetition and stopping](repetition-mechanism/README.md) | Prompt structure, attention and feed-forward activations | Repeated sequences and when generation stops |
| [Changing one internal vector](translation_norm_intervention/README.md) | Vector length or direction at a specific layer and token | Candidate scores, generated text and later activations |
| [Fine-tuning for game translation](qwen-lora-translation/README.md) | LoRA training data and objectives | Translation scores across evaluation sets |

## Reproduce a result

Run this command from the repository root with Python and NumPy. It checks the saved files and recomputes the translation results above without loading a model.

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
