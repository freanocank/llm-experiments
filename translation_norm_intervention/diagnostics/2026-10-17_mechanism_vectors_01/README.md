# Tracing bank in the original prompt

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

When we changed the vector for *bank*, the input to attention at layer 15 returned to almost its original length after normalization. The model then added the attention output to the scaled vector. The resulting vector pointed in a slightly different direction.

We ran `bank_finance_01` three times, once unchanged, once with half the original length and once with twice the original length. Each row compares one change with the original. A length ratio of 1 means equal lengths. A cosine of 1 means identical directions. The last two columns show the largest change in any component of the attention key (K).

| Scale | Normalized attention input length ratio | Cosine after attention addition | Max K change at layer 15 | Max K change at layer 16 |
|---|---:|---:|---:|---:|
| 0.5 | 0.999999415 | 0.990522209 | 1.14441e-05 | 2.2676 |
| 2.0 | 1.000000095 | 0.997244679 | 3.8147e-06 | 0.990933 |

The first-token scores for this sentence matched the main run under all three settings. The full vectors and attention caches are stored locally in `vectors/`.

[Summary](summary.json) · [Plan](frozen-plan.json) · [Capture script](frozen-capture.py) · [Layer comparisons](module-comparisons.json)

[Attention caches](cache-comparisons.json)

[All diagnostics](../README.md)
