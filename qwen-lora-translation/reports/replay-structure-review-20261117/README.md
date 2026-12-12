# Does extra practice with game variables reduce formatting problems?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

17 November 2026. We checked how two versions of the model translated the same 500 English items. **Each version triggered formatting checks on six translations, but only four flags overlapped.** Two additional items were flagged only in each version. In total, eight sources triggered a flag in at least one version. The other 492 triggered none.

## What changed during training?

Replay means training again on a selection of earlier examples. Starting from the same model, both runs used 256 examples, 256 updates and 13,616 target tokens. Examples were matched by game module and reference length in tokens.

- **Random matched** sampled from eligible matches. Of its 256 training examples, 93 contained complex variables.
- **Targeted** selected only examples containing complex variables. All 256 qualified.

A source qualified if it contained at least four bracket expressions or a bracket expression with a function call. This classification uses the English text. A separate check flags translations that trigger one or more of the original formatting rules. Multiple flags in a single translation count once.

## Did the same types of text trigger flags?

| Source set | Source type | Random matched | Targeted |
|---|---|---:|---:|
| Development | Complex variables | 2/19 | 3/19 |
| Development | Other | 1/181 | 0/181 |
| Previously tested | Complex variables | 1/44 | 2/44 |
| Previously tested | Other | 2/256 | 1/256 |

Of 63 sources with complex variables, three triggered a flag in the random run and five in the targeted run. On the remaining 437 sources the counts were three and one. With so few flags, these results show no clear benefit from targeted practice. Rules can produce false positives. A count of 6/500 cannot establish a human translation error rate.

## Checking the counts

The [summary](summary.json) gives totals in `pooled_descriptive` and breakdowns, case IDs and stop reasons in `splits`. The 200 development and 300 previously tested items had distinct IDs. We counted all outputs. This retrospective check involved no new inference, independent human review or replication across seeds.

The [recount script](recount.py) needs two item-level comparison files and four raw generation files. These six files contain project text and are absent from the public checkout. See `inputs` in `summary.json` for paths and hashes. With the files available locally, run this from the repository root.

```sh
python3 qwen-lora-translation/reports/replay-structure-review-20261117/recount.py
```

The [original design and examples in Chinese](../../docs/20-变量回放对照实验-20260927.md) cover overall scores and intervals. This additional check addresses formatting only.

[Back to reports](../README.md)
