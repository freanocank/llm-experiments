# How does a model decide what a game term means?

English | [中文](README_ZH.md) · [Repository home](../README.md)

<!-- directory-readme: v1 -->

> Their **support** roamed mid and set up two kills.

Here *support* means the player who helps teammates. Asked to translate that one word into Chinese, Qwen2.5-7B Base wrote **支持** (“help”). We changed four of the examples above the sentence and it wrote **辅助** (“the support player”).

Could we get the same change without editing the prompt? In one test we replaced a single internal vector just before the model began its answer. It switched from 支持 to 辅助. Moving the intervention to the line naming the word left the answer unchanged.

[Walk through the experiment in English](docs/README.md) · [Read the published article in Chinese](https://mp.weixin.qq.com/s/AVt4BvhKmAWiXCQspMEFkA)

## What did the experiments show?

| Question | What happened | Evidence |
|---|---|---|
| Can a score miss a good translation? | For *craft*, we compared 合成 (“combine”) with 手艺 (“skill”). In five settings the model chose a third word, 制作 (“make”). | [Five model and prompt combinations](results/replication_20260918/FINAL_REPORT.md) |
| Which parts of the sentence affect *support*? | Copying states at *roamed*, *mid* and *kills* changed 辅助 to 支持 at several layers. Reversing the swap never produced 辅助 in this test. | [Where we intervened](results/position_controls_20260918/FINAL_REPORT.md) · [The three context words](results/support_natural_cue_20261016/REPORT.md) |
| Do game examples help the model tell two senses apart? | With game examples, both models more often matched the reference lists for both sentences in a pair. A reviewer might accept other synonyms too. | [30 nouns in paired contexts](results/paired_senses_20261212/README.md) |
| After four identical answers, which sentences should we check again? | Of 339 initially stable sentences for Qwen2.5-7B, 14 changed their opening token under three new sets of game examples. Checking the 85 sentences with the smallest score gaps caught 13 of those changes. | [96 new nouns](results/runner_up_20261212/README.md) · [Sentence results](results/runner_up_20261212/outcomes.csv) |

**Which two scores do we compare?** In the early experiments we chose two possible translations and compared their first tokens. In the 96-word study we let the model rank its entire vocabulary for the first token of the translation. We averaged the gap between first and second place across four prompts. A change in the opening token might mean a different sense or just a different wording. The earlier [60-word test](results/alert_transfer_20261212/README.md) illustrates the distinction with *monitor*.

## Find the records

The [results guide](results/README.md) explains each study in English and links to the original answers and reports. The [research log](HANDOFF.md) traces changes in methods and human review in Chinese.

The [data folder](data/README.md) covers the early vocabulary and prompts. Later studies keep their inputs beside their results. See [scripts](scripts/README.md) for the scoring and generation code, [tests](tests/README.md) for checks on the implementation, and [review materials](outputs/README.md) and [Git exclusions](.gitignore) for files kept locally.
