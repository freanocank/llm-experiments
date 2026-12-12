# Tracing bank in the original prompt

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

At layer 15 the normalized attention input had nearly its original length. Adding the attention output to the scaled residual changed its direction.

We used `bank_finance_01` unchanged, halved the vector, then doubled it relative to baseline. A ratio near 1 means similar length. A cosine of 1 means the same direction. The last columns give the largest component change in the attention key K.

| Scale | Normalized attention input length ratio | Cosine after attention addition | Max K change at layer 15 | Max K change at layer 16 |
|---|---:|---:|---:|---:|
| 0.5 | 0.999999415 | 0.990522209 | 1.14441e-05 | 2.2676 |
| 2.0 | 1.000000095 | 0.997244679 | 3.8147e-06 | 0.990933 |

First-token scores matched the main run in all three cases. This is one example. Full vectors and caches remain local under `vectors/`.

[Summary](summary.json) · [Plan](frozen-plan.json) · [Capture script](frozen-capture.py) · [Layer comparisons](module-comparisons.json)

[Attention caches](cache-comparisons.json)

[All diagnostics](../README.md)
