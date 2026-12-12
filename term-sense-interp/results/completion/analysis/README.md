# Comparing candidates over their full length

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

For each candidate, score each of its tokens given the preceding ones and take the mean log probability. Subtract the everyday candidate’s mean from the gaming candidate’s. Compare that difference for the same term across two prompts before averaging over 216 terms.

This calculation scores supplied text. To inspect what the model wrote, read the 30 examples separately. The AI judgments there are provisional and some plausible alternatives fall outside the two candidates.

### Interpretation and paired data

[paired_recomputed.csv](paired_recomputed.csv) · [结果解读.md](结果解读.md)

### Thirty outputs and provisional judgments

[build_review.py](build_review.py) · [review30_ai_v1.csv](review30_ai_v1.csv) · [review30_ai_v1.json](review30_ai_v1.json) · [review30_ai_v1.md](review30_ai_v1.md)

### Recalculation and validation

[recompute.py](recompute.py) · [recompute.stdout.txt](recompute.stdout.txt) · [verification.json](verification.json)
