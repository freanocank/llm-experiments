# Can a few attention heads break a loop?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

This follow-up was designed after the history experiment had begun. Repeated random sequences identified 8 or 24 of 784 heads that most strongly attended to the next position in the previous copy. We then restricted those heads’ access to repeated history in the four original loops.

Two of eight candidate conditions left the original loop, compared with zero of 24 layer-matched random controls. Both changed answers still repeated. For craft without examples, masking the top 8 heads preserved 27 tokens of the old pattern. Masking the top 24 preserved all 48. The [joint report](../REPORT.md) also compares other positions.

## Where did the two departures occur?

See the [experiment across layers](../runs/README.md) for the same measure. Count the initial tokens that still match the old pattern, up to 48. Each candidate set had three random controls matched by layer and head count.

| Word | Examples | Top 8 masked | Top 24 masked | Six random controls |
|---|---:|---:|---:|---|
| craft | 0 | 27 | 48 | All 48 |
| craft | 1 | 48 | 24 | All 48 |
| craft | 8 | 48 | 48 | All 48 |
| support | 0 | 48 | 48 | All 48 |

A narrower test used the same top 24 heads but hid only the expected next-token positions in earlier copies. All four cases and 12 other-position controls kept the old pattern for 48 tokens. Including eight calibrations without an effective mask, none of the 56 trials ended. Performance on random sequences could not identify heads required by all four natural loops.

## Source files

**Check the shortlist, random controls and position comparisons**

[selected_heads.csv](selected_heads.csv) · [head_comparisons.csv](head_comparisons.csv) · [phase_comparisons.csv](phase_comparisons.csv)

**Compare individual trials with summary results**

[trial_results.csv](trial_results.csv) · [derived_results.json](derived_results.json)

**Inspect the follow-up plan, preserved materials and code**

[PLAN.md](PLAN.md) · [frozen/](frozen/) · [code/](code/README.md)

**Verify inputs, execution and checks**

[runs/](runs/README.md) · [run.log](run.log) · [analysis.log](analysis.log) · [validation.json](validation.json) · [INFERENCE_RELEASED.json](INFERENCE_RELEASED.json)

**See why the first launch produced no outputs**

[startup_failed_path_check/](startup_failed_path_check/README.md)

[Back to the mechanism study](../../README.md)
