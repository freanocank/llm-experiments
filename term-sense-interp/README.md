# How does a model choose the meaning of a game term?

English | [中文](README_ZH.md) · [Repository home](../README.md)

<!-- directory-readme: v1 -->

> Their **support** roamed mid and set up two kills.

Asked to translate just *support*, Qwen2.5-7B Base gave **支持** (help) with one set of examples and **辅助** (a player role) with another. The sentence stayed the same. In a separate test, researchers kept the entire prompt fixed and replaced part of the model’s internal state. The generated word changed in some conditions.

## Choose a question

| Question | Where to look | What to check |
|---|---|---|
| Can a model give a good translation even when its score looks bad? | [Five model and prompt configurations](results/replication_20260918/FINAL_REPORT.md) · Chinese | For *craft*, the score compares 合成 and 手艺. A third translation, 制作, can win. |
| Which part of the input affects *support*? | [Position comparison](results/position_controls_20260918/FINAL_REPORT.md) · [Context words](results/support_natural_cue_20261016/REPORT.md) · Chinese | The last token on the term line and the position just before the answer behave differently. Results on one sentence do not locate a general store of game knowledge. |
| Can examples help a model pick the right sense? | [30 nouns in paired contexts](results/paired_senses_20261212/README.md) | Check both sentences in a pair. Counting matches to a word list leaves synonyms and human judgment unresolved. |
| Will four identical answers stay the same? | [96 new nouns](results/runner_up_20261212/README.md) · [Sentence results](results/runner_up_20261212/outcomes.csv) | For Qwen2.5-7B, reviewing 85 of 339 initially stable sentences caught 13 of 14 first-token switches under three new sets of game examples. |

**Two different score gaps.** Earlier studies compare two translations chosen by the researchers. The 96-word study compares the two highest scores in the whole vocabulary at the first translation token. A change in that token measures stability. Assessing quality requires the full answer in context.

[Published article on replacing internal states (Chinese)](https://mp.weixin.qq.com/s/AVt4BvhKmAWiXCQspMEFkA) · [60-word warning test and the *monitor* example](results/alert_transfer_20261212/README.md)

## Trace a result

Start with the [experiment results](results/README.md) for reports and original responses, or the [reading guide](docs/README.md) for a worked example. [Study notes](HANDOFF.md) record changes in methods and the limits of human review.

The [data](data/README.md) cover the early vocabulary and prompts. Later studies store their own inputs with the results. [Scripts](scripts/README.md) and [tests](tests/README.md) include model-dependent tools. The [review materials](outputs/README.md) page explains what remains private. [Git exclusions](.gitignore) cover local files.
