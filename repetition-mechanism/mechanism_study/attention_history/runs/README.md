# What happened when the model could no longer read its own repetitions?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Blocking access to the repeated text at all 28 layers broke the original pattern in every case. The new text was repetitive too. For *craft* with one example, the model immediately started repeating 惊 (“surprise”). With no examples it produced a string of commas, then repeated 最终答案 (“final answer”).

## How quickly did the wording change?

We resumed four Instruct answers after the model had already repeated a passage four times. With no intervention, each followed the old pattern for another 48 tokens. We then hid the previous repetitions from selected layers, leaving the original input, the first token and the current position intact.

Each cell counts **tokens matching the old pattern before the first difference**. Zero means an immediate change. At 48, the model was still repeating the original text when the trial ended.

| Word | Examples | Layers 1–7 | 8–14 | 15–21 | 22–28 | All 28 |
|---|---:|---:|---:|---:|---:|---:|
| craft | 0 | 8 | 48 | 12 | 15 | 1 |
| craft | 1 | 9 | 14 | 48 | 22 | 0 |
| craft | 8 | 3 | 48 | 1 | 48 | 1 |
| support | 0 | 4 | 48 | 4 | 5 | 0 |

**Could hiding any text do this?** For each cell we ran four comparisons, blocking the same number of positions before the loop began. Hiding the loop changed the pattern in 15 of 20 tests. In 13 of those, all four controls kept the pattern. Just 3 of the 80 controls changed it, all for *craft* with one example. The controls also hid more distant tokens, so proximity could account for some of the difference. [Compare the controls](../history_comparisons.csv)

**Would restoring one position per copy bring the loop back?** After blocking all repeated text, we let the model read the expected next token in each earlier copy. For example, given “A B C A,” it could look back at the earlier B. None of the four [restoration tests](../position_restoration.csv) brought back the original 48-token sequence. The [full continuations](../trial_results.csv) show what it wrote instead.

## What makes up the 116 trials?

The 20 tests of loop history, 80 controls on earlier positions, four targeted restorations and 12 restorations of other positions add up to 116. None produced an end token. All 12 separate calibration checks reproduced the original sequence. A [path check](../startup_provenance_failure.log) on the first launch stopped before model loading because older files had moved.

[Plan](../PLAN.md) · [Code](../code/README.md) · [Figures](../figures/README.md) · [Saved checks](../validation.json) · [Follow-up on selected heads](../head_followup/README.md)

## Trial records

- **Calibrations and interventions**  [calibrations.jsonl](calibrations.jsonl) · [trials.jsonl](trials.jsonl)
- **Run settings and status**  [run_manifest.json](run_manifest.json) · [status.json](status.json)

[Mechanism study](../../README.md)
