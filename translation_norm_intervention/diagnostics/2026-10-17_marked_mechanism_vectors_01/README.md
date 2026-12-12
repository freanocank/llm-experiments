# Tracing the marked word bank

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The normalized attention input nearly regained its original length. The scaled residual was still added back. In both settings the attention keys differed more at layer 16 than at layer 15.

We used `bank_finance_01` unchanged, halved the vector, then doubled it relative to baseline. A ratio near 1 means similar length. A cosine of 1 means the same direction. The last columns give the largest component change in the attention key K.

| Scale | Normalized attention input length ratio | Cosine after attention addition | Max K change at layer 15 | Max K change at layer 16 |
|---|---:|---:|---:|---:|
| 0.5 | 0.999999421 | 0.989244017 | 1.33514e-05 | 1.71422 |
| 2.0 | 1.000000201 | 0.996664115 | 7.62939e-06 | 0.939776 |

After attention addition, residual lengths were 0.5404 and 1.9372 times baseline, respectively. First-token scores matched the main run in all three cases. This is one example. Full vectors and caches remain local under `vectors/`.

[Summary](summary.json) · [Plan](frozen-plan.json) · [Capture script](frozen-capture.py) · [Layer comparisons](module-comparisons.json)

[Attention caches](cache-comparisons.json)

[All diagnostics](../README.md)
