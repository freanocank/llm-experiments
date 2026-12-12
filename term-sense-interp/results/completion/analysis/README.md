# Comparing candidates over their full length

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

Take one proposed translation and score its tokens in sequence, using the earlier tokens as part of the input for the next one. Average their log probabilities. Repeat for the second translation. Subtract the everyday translation’s mean from the game translation’s mean.

For each term we repeated that calculation on two prompts and measured how much the difference changed. We then averaged the change over 216 terms.

For a look at what the model actually wrote, the 30 examples below include preliminary AI judgments. Some plausible answers fall outside both proposed translations.

### Interpretation and paired data

[paired_recomputed.csv](paired_recomputed.csv) · [结果解读.md](结果解读.md)

### Thirty outputs and provisional judgments

[build_review.py](build_review.py) · [review30_ai_v1.csv](review30_ai_v1.csv) · [review30_ai_v1.json](review30_ai_v1.json) · [review30_ai_v1.md](review30_ai_v1.md)

### Recalculation and validation

[recompute.py](recompute.py) · [recompute.stdout.txt](recompute.stdout.txt) · [verification.json](verification.json)
