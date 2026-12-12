# Tracing the marked word bank

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

We put brackets around *bank* in the sentence about depositing a paycheck. At layer 15, normalization brought the attention input back to almost its original length. The next layer still showed a much larger change in the attention key.

We ran `bank_finance_01` three times, once unchanged, once with half the original length and once with twice the original length. Each row compares one change with the original. A length ratio of 1 means equal lengths. A cosine of 1 means identical directions. The last two columns show the largest change in any component of the attention key (K).

| Scale | Normalized attention input length ratio | Cosine after attention addition | Max K change at layer 15 | Max K change at layer 16 |
|---|---:|---:|---:|---:|
| 0.5 | 0.999999421 | 0.989244017 | 1.33514e-05 | 1.71422 |
| 2.0 | 1.000000201 | 0.996664115 | 7.62939e-06 | 0.939776 |

After attention addition, residual lengths were 0.5404 and 1.9372 times baseline, respectively. The first-token scores for this sentence matched the main run under all three settings. The full vectors and attention caches are stored locally in `vectors/`.

[Summary](summary.json) · [Plan](frozen-plan.json) · [Capture script](frozen-capture.py) · [Layer comparisons](module-comparisons.json)

[Attention caches](cache-comparisons.json)

[All diagnostics](../README.md)
