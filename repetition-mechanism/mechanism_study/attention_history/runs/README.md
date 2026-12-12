# History masking in four naturally occurring loops

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Instruct produced short loops for craft with 0, 1 and 8 examples and support with none. Each trial resumed after four cycles and continued for at most 48 tokens. None of the 116 trials produced an end token.

## What if the model cannot look back at repeated text?

With no intervention all four cases followed the original pattern for 48 more tokens. We kept the inputs fixed and prevented attention in selected layers from reading history from the start of the loop. The current position and first token stayed available. The table counts **tokens matching the original cycle before the first difference**. Zero means an immediate change and 48 means no change before observation ended.

| Word | Examples | Layers 1–7 | 8–14 | 15–21 | 22–28 | All 28 |
|---|---:|---:|---:|---:|---:|---:|
| craft | 0 | 8 | 48 | 12 | 15 | 1 |
| craft | 1 | 9 | 14 | 48 | 22 | 0 |
| craft | 8 | 3 | 48 | 1 | 48 | 1 |
| support | 0 | 4 | 48 | 4 | 5 | 0 |

**Location mattered.** Each cell had four controls that hid the same number of earlier positions. Fifteen of the twenty cells departed from the original pattern. In thirteen of those, all four controls kept the pattern. Three of the 80 earlier-position controls also changed, all for *craft* with one example. Earlier positions are more distant, so repetition and distance are still entangled. [Compare groups](../history_comparisons.csv)

**New repetitions appeared.** With all layers masked, each answer preserved at most one token of the original cycle before changing to another short loop. Restoring access to the position of the expected next token in each copy failed to bring back the original 48 tokens in all four cases. Those positions alone were insufficient. See the [restoration tests](../position_restoration.csv) and [full continuations](../trial_results.csv).

## What makes up the 116 trials?

There were 20 region masks, 80 controls on earlier positions, four targeted restorations and 12 restorations of other positions. A separate 12 calibration checks all reproduced the original sequence with no effective mask. A [startup check](../startup_provenance_failure.log) stopped before model loading because older files had moved.

[Plan](../PLAN.md) · [Code](../code/README.md) · [Figures](../figures/README.md) · [Saved checks](../validation.json) · [Follow-up on selected heads](../head_followup/README.md)

## Source files

**Separate calibration records from actual interventions**

[calibrations.jsonl](calibrations.jsonl) · [trials.jsonl](trials.jsonl)

**Check settings and completion**

[run_manifest.json](run_manifest.json) · [status.json](status.json)

[Back to the mechanism study](../../README.md)
