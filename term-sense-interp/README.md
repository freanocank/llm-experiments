# How does a model decide what a game term means?

English | [中文](README_ZH.md) · [Repository home](../README.md) · `term-sense-interp/`

<!-- directory-readme: v1 -->

*Their support roamed mid and set up two kills.* Here *support* is a player role. Qwen2.5-7B Base answered 支持 (*help*). What would change its mind?

**Changing four examples switched the answer to 辅助 (*support player*).** With the prompt fixed, replacing one vector just before the answer did the same. Replacing it on the line naming the word left 支持 unchanged.

## Project directory

- **Follow a word**  [`docs/`](docs/README.md) explains one prompt. [`results/`](results/README.md) links to answers, interventions and tests on new words.
- **Check the inputs**  [`data/`](data/README.md) holds early terms and prompts. Later inputs sit beside results. [`outputs/`](outputs/README.md) describes the review.
- **Check the code**  [`scripts/`](scripts/README.md) covers generation and scoring. [`tests/`](tests/README.md) explains the checks. Some programs load a model.

## What did the experiments show?

| Question | What happened | Evidence |
|---|---|---|
| Can a score miss a good translation? | For *craft*, we compared 合成 (“combine”) with 手艺 (“skill”). In five settings the model chose a third word, 制作 (“make”). | [Five model and prompt combinations](results/replication_20260918/FINAL_REPORT.md) |
| Which parts of the sentence affect *support*? | Copying states at *roamed*, *mid* and *kills* changed 辅助 to 支持 at several layers. Reversing the swap never produced 辅助 in this test. | [Where we intervened](results/position_controls_20260918/FINAL_REPORT.md) · [The three context words](results/support_natural_cue_20261016/REPORT.md) |
| Do game examples help the model tell two senses apart? | With game examples, both models more often matched the reference lists for both sentences in a pair. A reviewer might accept other synonyms too. | [30 nouns in paired contexts](results/paired_senses_20261212/README.md) |
| After four identical answers, which sentences should we check again? | Of 339 initially stable sentences for Qwen2.5-7B, 14 changed their opening token under three new sets of game examples. Checking the 85 sentences with the smallest score gaps caught 13 of those changes. | [96 new nouns](results/runner_up_20261212/README.md) · [Sentence results](results/runner_up_20261212/outcomes.csv) |

**Which two scores do we compare?** In the early experiments we chose two possible translations and compared their first tokens. In the 96-word study we let the model rank its entire vocabulary for the first token of the translation. We averaged the gap between first and second place across four prompts. A change in the opening token might mean a different sense or just a different wording. The earlier [60-word test](results/alert_transfer_20261212/README.md) illustrates the distinction with *monitor*.

[Published article in Chinese](https://mp.weixin.qq.com/s/AVt4BvhKmAWiXCQspMEFkA) · [`HANDOFF.md`](HANDOFF.md) records changes in the methods and review process in Chinese. [`.gitignore`](.gitignore) lists local exclusions.
