English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

# Structural review of the frozen replay outputs

This reanalysis pairs both replay arms on the same English segment. The 200 development and 300 previously exposed regression segments have disjoint segment IDs. All saved outputs are included.

| Set | Source stratum | Random matched | Targeted complex |
| --- | --- | --- | --- |
| Development | Complex expressions | 2/19 | 3/19 |
| Development | Other | 1/181 | 0/181 |
| Regression | Complex expressions | 1/44 | 2/44 |
| Regression | Other | 2/256 | 1/256 |

Each arm has 6 of 500 items flagged. Four are flagged by both arms. Two are exclusive to each arm. The source stratum and per-output structural flags use the original replay definitions. The analysis is retrospective and descriptive. Human semantic accuracy, cross-seed stability, and the intervention in the paper remain open.

- [Recount script](recount.py) matches raw generations to the comparison, verifies their fingerprints, and recomputes the original structural flags.
- [Results](summary.json) contain paired counts by source stratum, stop reasons, case IDs, and input fingerprints.
- [Original replay design and results](../../docs/20-变量回放对照实验-20260927.md) provide training controls, overall scores, intervals, and case descriptions.

Run `python3 qwen-lora-translation/reports/replay-structure-review-20261117/recount.py` from the repository root to print the same aggregate. The recount uses the existing text rules without model execution or human semantic review.
