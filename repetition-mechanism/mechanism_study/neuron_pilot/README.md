# Does suppressing a group of units stop repetition?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Two of three Instruct craft loops were used to select feed-forward network (FFN) units and the third to test them. Rotating the test case and choosing 128 or 1,024 units gave six candidate interventions. Within 96 tokens, one left the old loop and none ended. The original chat answer survived 26 of 36 corresponding checks.

Some random controls failed to match the intervention strength within layers. Read the precision audit before drawing conclusions about the selected units.

## What did the one changed output say?

With *craft* and no examples held out, 1,024 units were selected using the other two cases. Setting their outputs to zero preserved the original first 14 tokens. Then the model varied the wording of “final answer” while still repeating 制作 制作. The exact-loop detector no longer fired, though a reader could see the repetition. [Full text](REPORT.md)

| Held-out example count | Tokens still matching with 128 units suppressed | With 1,024 | Unchanged chat answers at each size |
|---|---:|---:|---|
| 0 | 96 | 14 | 5/6 and 4/6 |
| 1 | 96 | 96 | 5/6 and 4/6 |
| 8 | 96 | 96 | 4/6 and 4/6 |

A count of 96 means no departure during observation. Six separate chat inputs tested whether the model still produced its original answers. Some instances of 支持 became 支持位 or 支持英雄. Preservation measures exact token agreement. It cannot tell whether a translation improved.

## What went wrong with the random controls?

Zeroing the same number of randomly selected units in each layer left the original pattern intact in all 18 trials. A second control randomly perturbed units to try to match the magnitude of the candidate intervention. Eight of 18 trials departed, but 17 exceeded 2% relative error at one or more layer positions. All 108 corresponding chat checks exceeded the threshold too. The [precision audit](precision_audit/README.md) illustrates one rounding error. These comparisons cannot establish which intervention works better at equal strength.

## Source files

**Read the findings, interpretation and report excerpt**

[REPORT.md](REPORT.md) · [interpretation.md](interpretation.md) · [report_section.md](report_section.md)

**Investigate control mismatches and numerical precision**

[validation.json](validation.json) · [energy_control_failures.json](energy_control_failures.json) · [precision_audit/](precision_audit/README.md) · [precision_audit.log](precision_audit.log)

**Compare the plan, preserved inputs and code**

[PLAN.md](PLAN.md) · [frozen/](frozen/) · [code/](code/README.md)

**Inspect all 48 loop trials and 288 chat checks including controls**

[results/](results/README.md) · [loop_results.csv](loop_results.csv) · [chat_preservation.csv](chat_preservation.csv) · [aggregate_results.csv](aggregate_results.csv) · [derived_results.json](derived_results.json)

**Trace the analysis error, later checks and resource release**

[analysis_initial_failure.log](analysis_initial_failure.log) · [analysis.log](analysis.log) · [control_test.log](control_test.log) · [INFERENCE_RELEASED.json](INFERENCE_RELEASED.json)

[Back to the parent guide](../README.md)
