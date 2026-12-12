# Where the decision to stop changed

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The first two figures show what the model predicted. The third shows what it actually wrote after an intervention. Figures 4 and 5 start later, once the model was already repeating itself.

| Figure | What to look for | Scalable copy |
|---|---|---|
| [1. After the translation](01_answer_boundary.png) | Compare the probability of an immediate stop after the same word in both formats. | [SVG](01_answer_boundary.svg) |
| [2. Predictions by layer](02_layer_readouts.png) | How early do the projected scores differ? Later layers can still change the final choice. | [SVG](02_layer_readouts.svg) |
| [3. Transferring a state](03_stopping_interventions.png) | After block 25, *craft* changes in both directions. Compare *support* at the same block. | [SVG](03_stopping_interventions.svg) |
| [4. Previous repetitions](04_loop_history.png) | From one copy to two, five of the seven cases show a drop in mean token probability. | [SVG](04_loop_history.svg) |
| [5. Transfers during a loop](05_loop_interventions.png) | Transferring states between one and eight copies left all 24 continuations on the old pattern for 48 tokens. | [SVG](05_loop_interventions.svg) |

[Underlying tables and explanations](../analysis/README.md)

[Mechanism study](../README.md)
