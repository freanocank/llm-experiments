# Can a few attention heads break a loop?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Suppose the text reads “A B C A.” As the model reads the second A, does it look back at the earlier B to predict what comes next? We used repeated random sequences to rank 784 attention heads by how strongly they looked at that position. Then we blocked the top 8 or top 24 heads from reading repeated text in the four real loops. We designed this follow-up after the first history experiment had begun.

Two of eight tests changed the wording, compared with none of the 24 random controls. Both changed answers still repeated. The clearest surprise came with *craft* and no examples. Blocking eight heads disrupted the loop after 27 tokens. Blocking a larger set containing all eight left the entire 48-token sequence intact.

## How long did the original pattern last?

As in the [experiment across layers](../runs/README.md), we counted tokens up to the first change. For each set of heads, we chose three random sets with the same number of heads in each layer.

| Word | Examples | Top 8 masked | Top 24 masked | Six random controls |
|---|---:|---:|---:|---|
| craft | 0 | 27 | 48 | All 48 |
| craft | 1 | 48 | 24 | All 48 |
| craft | 8 | 48 | 48 | All 48 |
| support | 0 | 48 | 48 | All 48 |

A narrower test hid only positions like the earlier B in our example. All four tests with the top 24 heads and all 12 controls masking other positions kept the pattern for 48 tokens.

The [joint report in Chinese](../REPORT.md) covers 56 trials, including eight checks with no positions blocked. The model never emitted an end marker. These tests leave open which heads, if any, all four loops depend on.

## How to trace a head selection

- **Head rankings and controls**  [selected_heads.csv](selected_heads.csv) · [head_comparisons.csv](head_comparisons.csv) · [phase_comparisons.csv](phase_comparisons.csv)
- **Trial results**  [trial_results.csv](trial_results.csv) · [derived_results.json](derived_results.json)
- **Plan and implementation**  [PLAN.md](PLAN.md) · [frozen/](frozen/) · [code/](code/README.md)
- **Logs and validation**  [runs/](runs/README.md) · [run.log](run.log) · [analysis.log](analysis.log) · [validation.json](validation.json) · [INFERENCE_RELEASED.json](INFERENCE_RELEASED.json)
- **First launch and path error**  [startup_failed_path_check/](startup_failed_path_check/README.md)

[Mechanism study](../../README.md)
