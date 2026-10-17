# Fixed-case module and KV capture

English | [中文](README_ZH.md)

Three fresh CPU FP32 forwards on bank_finance_01: clean and L15 alpha0.5/2. The full first-token logits exactly match the corresponding primary-run arrays. All causal-prefix module/KV checks pass. This is one fixed technical example, not additional independent semantic evidence.

| alpha | Source input-norm ratio | Residual-after-attention cosine | L15 source K max delta | L16 source K max delta |
|---|---:|---:|---:|---:|
| 0.5 | 0.999999415 | 0.990522209 | 1.14441e-05 | 2.2676 |
| 2.0 | 1.000000095 | 0.997244679 | 3.8147e-06 | 0.990933 |

Immediate normalization approximately cancels scaling; the attention residual changes direction and later source KV differences become much larger. Small nonzero L15 differences remain, so no exact scale-invariance claim is made.

- [Frozen plan](frozen-plan.json) and [capture code](frozen-capture.py).
- [Summary](summary.json), [module geometry](module-comparisons.json), [layerwise KV changes](cache-comparisons.json).
- `vectors/alpha_1.0.npz`, `alpha_0.5.npz`, `alpha_2.0.npz`: local full hidden vectors at source/previous/readout and all-position KV arrays. They are indexed local attachments, absent from normal Git clones.
