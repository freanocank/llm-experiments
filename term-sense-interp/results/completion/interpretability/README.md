# What does “100% recovery” mean for ace?

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

For *ace*, we compared Qwen2.5-7B’s scores for the first tokens of 一人团灭 (“one player wipes out the other team”) and 王牌 (“an ace”). The game candidate trailed the everyday candidate in both sentences. Its margin was −9.03125 in the everyday context and −4.125 in the game context.

We kept the everyday prompt unchanged. After block 25, just before the model began its translation, we replaced the vector at the end of the prompt with the corresponding vector from the game sentence.

The [new margin](ace_walkthrough.stdout.txt) was exactly −4.125. The change of +4.90625 covered the full distance between the original scores. That is the 100% in the heading. The everyday candidate still led.

## How often did a state from the same term have more effect?

Of 220 terms with replacement data, 216 also met the criteria for the layer analysis. For each one we compared three changes of similar size. We copied the state from the same term in a game context, moved toward the state of another term, or moved in a random direction.

| After block 25 in the 7B model | Average change in margin |
|---|---:|
| Same term in a game context | +5.121 |
| Another term | +3.690 |
| Random direction | +0.485 |

The same term had the larger effect in 146 of 216 comparisons with another term. Some of the change could reflect information shared across game contexts, since other terms also shifted the scores appreciably.

The [full report](研究目的与机制证据.md) examines another possible clue. Sometimes the game candidate led at an intermediate layer and the everyday candidate overtook it by the end. This happened for 161 of 216 terms in game sentences and, more often, for 186 of 216 in everyday sentences. Treating that reversal as evidence of unused game knowledge would flag many ordinary uses too.

### Recheck ace

[ace_case.csv](ace_case.csv) · [ace_walkthrough.py](ace_walkthrough.py) · [ace_walkthrough.stdout.txt](ace_walkthrough.stdout.txt)

### Read the report and figures

[figures](figures/README.md) · [研究目的与机制证据.md](研究目的与机制证据.md)

### Compare layers before an intervention

[early_late_signs.csv](early_late_signs.csv) · [final_output_contrasts.csv](final_output_contrasts.csv) · [lens_conditions.csv](lens_conditions.csv) · [lens_contrasts.csv](lens_contrasts.csv) · [lens_per_term.csv](lens_per_term.csv)

### Compare controls for the same terms

[patch_contrasts.csv](patch_contrasts.csv) · [patch_modes.csv](patch_modes.csv) · [patch_per_term.csv](patch_per_term.csv) · [sensitivity.csv](sensitivity.csv)

### Analysis and plotting

[analyze.py](analyze.py) · [analyze.stdout.txt](analyze.stdout.txt) · [build_report.py](build_report.py) · [plot.py](plot.py) · [plot.stderr.txt](plot.stderr.txt) · [plot.stdout.txt](plot.stdout.txt)

### Verification and earlier document copies

[document_before](document_before/README.md) · [document_changes.json](document_changes.json) · [figures_manifest.json](figures_manifest.json) · [final_validation.json](final_validation.json) · [verification.json](verification.json)
