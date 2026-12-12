# Reading the experiment workbook and reviewer notes

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The workbook shows each English passage alongside its existing Chinese translation and each model’s version. **The Excel file, previews and backups contain game text and stay local.** Public records include [aggregate scores](../README.md), the [update receipt](../challenge100-queue-20261012/workbook-update-receipt.json) and [checks after saving](../challenge100-queue-20261012/workbook-postcommit-check.json).

## What to look for in the local workbook

| Question | Where to look |
|---|---|
| How do translations differ? | 逐条对照 aligns the same 200 development items across columns. Reviewers writing in the yellow cells in column J can see the system names. |
| Which checkpoint had the lowest validation loss? | 纯 SFT 轮数矩阵 shows all four epochs. The first had the lowest loss. See the [epoch report](../sft-epochs-2026-09-22/README.md). |
| Did a parameter change help? | Compare the same sources at the same step. Some plots space checkpoints evenly even though steps 1,000 and 1,006 are only six updates apart. The narrow range on the COMET axis also makes small changes look larger. |
| How did systems handle the challenge? | 挑战集结果 gives scores, 挑战集100对照 aligns the 100 sources across systems and 挑战集案例 shows selected examples. |

## Why do older notes give different sheet counts?

The workbook grew from 22 September 2026 onward. It had 37 sheets at one point on 23 September and 114 on 6 October. After the challenge update on 12 October, the verification record lists 190 sheets, 265 charts, 1,300 challenge translations and 220 new cells awaiting review.

The later [preference comparison](../seed44-semantic-queue-20261014/closure.json) used a separate workbook. Raw generations, logs and scoring records remain with their runs. To trace a value, identify the update and check the [corresponding run](../../runs/README.md). See the [output guide](outputs/README.md) for the local file location.

<details>
<summary>Earlier workbook updates as recorded at each step</summary>

C750 update saved: column T adds 200 translations; GRPO detail and its eight charts extend through 750 groups. The workbook remains 13 sheets and 30 charts, with 2,400 model translations; reviewer column J is preserved. See metricx-c750-update-receipt.json alongside the workbook.

MetricX GRPO checkpoint update: R/S append all 400 translations from C groups 250/500; reviewer column J is unchanged. Two new sheets hold checkpoint scores, paired intervals, the first 500 training groups and eight native charts. The workbook now has 13 sheets, 30 charts and 2,200 model translations over the same 200 items. These are intermediate validation outputs, not a completed C arm or independent test. The original 155,463 existing cells and their styles, 200 note cells and all 22 prior chart parts were verified unchanged. Source and preservation receipts are saved alongside the workbook.

The mutable master workbook is `outputs/export-04/实验记录与译文评价.xlsx`. It contains all 200 validation records, source/reference/system translations, a yellow free-text reviewer column, metrics, step logs and native editable charts.

The separate pure-SFT matrix contains all four completed epochs, with epoch 1 selected by the predeclared validation-loss rule. The workbook now has 11 sheets and 22 native editable charts. Its 4,024 epoch logs remain intact; a new parameter log sheet has 3,018 rows, including 1,006 historical reference updates and 2,012 new updates. The review sheet contains 200 records and eight system translations per record. New columns O/P contain rank16 and lower-learning-rate outputs; reviewer column J is preserved. The original six-system matrix and epoch-1 GRPO initialization remain unchanged. These validation data select checkpoints; final test/challenge outputs remain ungenerated.

Updates back up the current file, preserve the 200 reviewer notes and abort if the workbook changes on disk while an update is in progress. The workbook is editable evidence for review, not an immutable initial-hash artifact. Original model outputs and logs remain separately frozen.

Parameter curves use range-backed lines with equally spaced samples, stated in their titles. Labels retain exact update steps; the 1000-to-1006 interval is not proportional. The final training window contains six updates. The COMET chart explicitly uses a zoomed value axis; the table retains exact scores and paired intervals.

The previous `final-verification.json` retains checks for the four-epoch version. `ablation-final-verification.json` checks the 400 new translations, parameter logs, summaries and intervals, and preserves original cells, notes and chart bindings. All 1,600 translations remain available. The new parameter matrix adds six charts for COMET, validation loss, training loss, update time, gradient norm and peak Metal allocation. The user's flagged reference issue for sample 016 is recorded separately in `reference-review.local.json`; the frozen reference and scores are retained.

| Directory | Contents |
|---|---|
| [outputs/](outputs/README.md) | Workbook and verification materials |


Fourth-cell update: column Q adds all 200 rank16/lr5e-6 translations; column J retains reviewer notes. The parameter sheets now contain four configurations, 4,024 training rows and six updated native charts. No extra worksheets were added; 11 tabs and 22 charts remain.


Latest continuation append: column W contains all 200 translations, a new continuation matrix adds four native charts, and the training detail gains 6,463 rows. The workbook has 16 sheets, 42 charts and 3,000 system translations. All 200 reviewer-note cells and 256,916 prior cells/styles were preserved; independent staged and saved verification found no errors. The receipt is in the workbook output folder.

D-arm append: columns X/Y/Z/AA contain all 200 full translations from each of four checkpoints. Two new D-arm sheets and seven native charts brought the workbook to 18 sheets, 49 charts and 3,800 system translations at that stage. All 200 reviewer-note cells in column J, 330,617 prior cells/styles and earlier charts were verified preserved before and after saving. See the receipt (local only).

Low-learning-rate append: column AB contains 200 selected translations, the existing expanded-SFT detail adds all 6,463 updates, and a new sheet has four native charts. The workbook now has 19 sheets, 53 charts and 4,000 system translations. Independent checks before and after saving preserved all 200 reviewer cells in J, 358,984 prior cells and styles, and prior charts. See the receipt (local only). Earlier counts in this file describe historical stages.

The formal F append adds 200 translations from each of the four prelisted checkpoints to columns AC/AD/AE/AF, two F sheets, seven native charts and all 1,003 training groups. The workbook now has 21 sheets, 60 charts and 4,800 system translations. Independent staged and committed checks preserved the 200 reviewer cells in J, 432,664 prior cells and styles, and prior charts. See the receipt (local only). Earlier counts are historical snapshots.

The expanded-SFT rank16 append adds all 200 selected translations to column AG, a rank16 metric matrix and 6,463-step detail sheet, and four native charts. The current workbook has **23 sheets, 64 charts and 5,000 system translations**. Independent XML checks before and after saving found no errors and preserved the 200 editable reviewer cells in J, 461,033 prior cells and styles, and all earlier charts. The receipt (local only) records source and workbook hashes; the new column, matrix, charts and detail were visually inspected.

The expanded-SFT higher-learning-rate append adds all 200 selected translations to column AH, a metric matrix, the 6,463-step training detail, and four native charts. The current workbook has **25 sheets, 68 charts and 5,200 system translations**. Independent checks before and after saving found no errors and preserved all 200 editable reviewer cells in J, 534,755 prior cells and styles, and earlier charts. The receipt (local only) records source and workbook hashes. Earlier counts above are historical snapshots.


### Effective batch 2 archive (version 20261003)

Current workbook: 99 sheets and 178 native charts. Five new effective-batch sheets preserve all prior 94 sheets, 172 charts, and manual notes. New translation review uses L/M and pair review uses J/K. SHA256 4f6a567b877f8ef9ae983157f897a53e4cc4959777cca7538c48d4a596ebffcc. Independent readback: ../coverage-accum-queue-20261003/workbook-postcommit-check.json.

Independent replay completed and audited: 104 sheets, 184 charts, all previous cells and manual notes preserved. New translation review L/M and training review J/K.

</details>

[Back to reports](../README.md)
