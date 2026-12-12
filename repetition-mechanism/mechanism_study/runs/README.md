# Why are there 65 measurements for 24 answers?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

We planned three measurements per answer. The first came at the end of the prompt, the second after a fixed translation and the third at the end of the model's own first line. In seven Base answers, the line break shared a token with adjacent text. Measuring just before that line break would have meant splitting a token. We kept those seven records and marked them as skipped.

| Model | Usable positions | Short loops | Tests with different histories |
|---|---:|---:|---:|
| [Base](base/README.md) | 29 of 36 | 3 | 18 |
| [Instruct](instruct/README.md) | 36 of 36 | 4 | 24 |

Each short loop had six histories. Four contained one, two, four or eight copies. Two shuffled the earlier copies while keeping the most recent one intact. We also transferred internal states in the Instruct runs.

[Execution log](run.log) · [Model cleanup record](INFERENCE_RELEASED.json)

[Mechanism study](../README.md)
