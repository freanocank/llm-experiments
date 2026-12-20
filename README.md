# LLM Behavior & Interpretability

English | [中文](.project/README_ZH.md) · [Experiment index](.project/docs/reading-guide.md) · [Data and code](.project/docs/reading-guide.md#data-and-code)

<!-- directory-readme: v1 -->

How does a model choose a word or a move? Start with one of the six questions below. To check a result without downloading a model, [recompute the first-token counts](#reproduce-the-first-token-results) from the saved outputs.

[`repetition-mechanism/`](repetition-mechanism/README.md)<br>
**Why keep writing?** Qwen2.5-7B-Instruct hit the 1,024-token limit on all six plain-text prompts. In chat, all six answers stopped after one word.

[`term-sense-interp/`](term-sense-interp/README.md)<br>
**Same prompt, different word?** Swapping one vector before Qwen answered changed *support* from 支持 (*help*) to 辅助 (*support player*).

[`qwen-lora-translation/`](qwen-lora-translation/README.md)<br>
**Can fine-tuned Qwen beat DeepSeek?** On all three metrics, Qwen trailed DeepSeek’s ten-run average on 300 regular game texts and led on 100 difficult ones.

[`translation_norm_intervention/`](translation_norm_intervention/README.md)<br>
**What if we double one vector?** Doubling a word’s vector at layer 3 of Qwen2.5-1.5B changed 11 of 24 sentence translations. A date became an apple.

[`nethack-agent-interp/`](nethack-agent-interp/README.md)<br>
**What guides a NetHack agent?** In 24 rooms, rewording a coordinate rule changed 47/48 first moves. Switching targets changed 5/48.

[`selector-bias/`](selector-bias/README.md)<br>
**Does a selected sample preserve writing style?** Question marks appeared in 20.35% of selected messages from one ChatGPT archive. Matching by quarter and length gave a baseline of 27.31%.

<details>
<summary>Two examples up close — an agent that changed direction and a translation that looked stable</summary>

### Two ways to miss a target

In [one NetHack room](nethack-agent-interp/README.md), one target is due north and the other due south. Tell Qwen3.5-4B that “x increases to the east” and it chooses east for either target. Say “x decreases to the west” and it chooses west for both. Both instructions, translated here from Chinese, describe the same coordinate system. All four moves were wrong. Later experiments checked where the agent ended up after two steps.

### Can four identical answers hide a close call?

*Sandals violate the restaurant’s dress code.* Asked to translate just *code*, Qwen2.5-7B answered 规定 (*rule*) four times. 代码 (*computer code*) came second each time. With six new sets of examples, 代码 won twice, once with gaming examples and once with everyday examples.

In the [word-sense study](term-sense-interp/README.md), Qwen gave the same translation on all four initial prompts for 339 sentences. The same first token won each time, with no ties. We ranked the sentences by the average gap between the top two scores at that step. The 85 closest calls included **13 of the 14 sentences** where the first token changed under three new sets of gaming examples.

Five other translations changed later in the answer. For example, 种子 (*seed*) became 种子选手 (*seeded player*). Deciding which translation fits requires the original sentence.

</details>

## Reproduce the first-token results

Run this command from the repository root with Python and NumPy. It checks the saved files and recomputes how often the first token changed without loading a model.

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

## License

The [MITNC-1.0 License](LICENSE) covers only the original source code by freanocank. It grants no rights to the datasets, prompts, model outputs, papers, figures, other research materials or third-party content.

The [frozen NetHack agent](nethack-agent-interp/frozen/LICENSE) retains its own MIT license. The MetricX and Transformers files marked with the [Apache License 2.0](.project/docs/Apache-2.0.txt) retain their upstream terms and copyright notices.
