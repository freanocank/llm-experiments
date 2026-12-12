# What does “100% recovery” mean for ace?

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

Qwen2.5-7B gave the gaming candidate’s first token a lower score than the everyday candidate’s. Subtracting the latter from the former gave −9.03125 in the everyday sentence and −4.125 in the game sentence. Researchers kept the everyday prompt and copied in the game sentence’s state after block 25, at the point just before the answer.

The [recorded result](ace_walkthrough.stdout.txt) was exactly −4.125. The change of +4.90625 covered the entire gap between contexts, yet the score was still negative. This tells us how far the score moved. We still need the generated answer to judge its translation.

## Does the same effect appear across words?

There were 220 terms with replacement data. Excluding four to use the same 216 terms as the layer analysis, the team compared equally large changes using another term or a random direction. At block 25 in 7B, the same term moved the score by +5.121 on average, another term by +3.690 and a random direction by +0.485. The same term beat the other term in 146 of 216 comparisons. The other term also had a substantial effect, so these numbers cannot isolate knowledge unique to the word.

The [full report](研究目的与机制证据.md) also checks an apparent clue to hidden knowledge. In 7B, a gaming lead at an intermediate layer followed by an everyday lead at the end occurred for 161 of 216 terms in game contexts and 186 of 216 in everyday contexts. This pattern does not uniquely identify unused game knowledge.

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
