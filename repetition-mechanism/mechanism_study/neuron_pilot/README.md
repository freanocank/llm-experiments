# Can we stop a loop by silencing selected feed-forward units?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Instruct fell into a loop on three *craft* prompts. We used two of those answers to find the feed-forward network (FFN) units whose activity increased most as the passage began repeating. We set their outputs to zero in the third answer. Each answer took a turn as the test case, once with 128 units silenced and once with 1,024.

Only one of the six tests changed the wording. None produced an end marker in the next 96 tokens. In separate checks on the chat prompts, the model reproduced 26 of 36 original answers exactly.

## What did the one changed output say?

The exception was *craft* with no examples and 1,024 units silenced. The first 14 tokens still matched. Then the model changed “final answer (concise and compliant)” to “final answer (most concise and compliant).” It kept writing 制作 制作 (“make make”) after each heading. The exact-repeat detector missed the repetition because the wording varied. [Read the original text](REPORT.md)

| Held-out example count | Tokens still matching with 128 units suppressed | With 1,024 | Unchanged chat answers at each size |
|---|---:|---:|---|
| 0 | 96 | 14 | 5/6 and 4/6 |
| 1 | 96 | 96 | 5/6 and 4/6 |
| 8 | 96 | 96 | 4/6 and 4/6 |

A count of 96 means the original pattern lasted throughout the trial. The last column shows how often the model still answered six chat prompts exactly as it had before, including the end marker. For example, changing 支持 to 支持位 or 支持英雄 counted as a difference regardless of how well either translation fit.

## What went wrong with the random controls?

Setting the same number of randomly chosen units to zero in each layer left the pattern intact in all 18 trials. A second control changed random units by an amount intended to match the original intervention. Eight of those 18 trials changed the pattern.

The [first analysis](analysis_initial_failure.log) stopped when it found that the actual changes differed from the intended ones. In 17 of the 18 trials and all 108 corresponding chat checks, at least one layer at one token position exceeded the 2% error tolerance. The [precision audit](precision_audit/README.md) shows how rounding erased one small change entirely. We therefore can’t compare the two interventions as if they had the same strength.

## Experimental records

- **Report and interpretation**  [REPORT.md](REPORT.md) · [interpretation.md](interpretation.md) · [report_section.md](report_section.md)
- **Numerical checks**  [validation.json](validation.json) · [energy_control_failures.json](energy_control_failures.json) · [precision_audit/](precision_audit/README.md) · [precision_audit.log](precision_audit.log)
- **Design and implementation**  [PLAN.md](PLAN.md) · [frozen/](frozen/) · [code/](code/README.md)
- **48 loop trials and 288 chat checks, including controls**  [results/](results/README.md) · [loop_results.csv](loop_results.csv) · [chat_preservation.csv](chat_preservation.csv) · [aggregate_results.csv](aggregate_results.csv) · [derived_results.json](derived_results.json)
- **Logs and testing**  [analysis_initial_failure.log](analysis_initial_failure.log) · [analysis.log](analysis.log) · [control_test.log](control_test.log) · [INFERENCE_RELEASED.json](INFERENCE_RELEASED.json)

[Mechanism study](../README.md)
