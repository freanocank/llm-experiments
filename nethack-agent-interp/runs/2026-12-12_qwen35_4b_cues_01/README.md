# Direction cues and conflicting maps

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Articles 2 and 3 share [80 isolated dsh proposals](outputs/decisions.jsonl). All calls parsed successfully. No game actions were executed. The eight layouts were seen in the first pilot and include reflections.

| Condition | Same as target |
|---|---|
| Map only | 5/8 |
| Map and unknown | 5/8 |
| Map and correct direction | 8/8 |
| Unique maps with distant floors removed | 2/4 |
| Unique direction labels alone | 4/4 |

The first two conditions each solved 1/4 complete mirror pairs, versus 4/4 with the right cue. Label-only trials test copying into a tool. For each of eight maps, each of three incorrect directions was placed before and after the grid. All 48 first choices followed the label. The 5 previously correct maps account for 30 reversals. The task supplied no precedence rule. The simplified label differs from the full NetHack display. These outcomes do not show that the model failed to process the map.

[Plan](inputs/design.md) · [Case builder](inputs/design.py) · [Cases](inputs/cases.jsonl) · [Runner](inputs/run.py) · [Agent](inputs/agent.mjs) · [Manifest](run-manifest.json) · [Analysis](analysis.json)

Run `python3 -B check.py` here to verify the recorded results. Add `--tokenizer` with the local tokenizer installed to verify token roundtrips.
