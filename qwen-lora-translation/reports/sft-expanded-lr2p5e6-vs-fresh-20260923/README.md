# Expanded SFT: direct paired half-rate versus fresh comparison

English | [中文](README_ZH.md)

This read-only analysis aligns the same 200 validation records, leakage groups, source/reference strings and prior system outputs across two completed reports. It recomputes corpus BLEU/chrF and 2,000 paired bootstrap resamples over 21 groups with seed 42. It reruns neither generation nor COMET.

| Half-rate minus expanded fresh | Mean difference | Descriptive paired 95% interval |
|---|---:|---:|
| COMET | −0.00136079 | −0.00480637 to +0.00157622 |
| BLEU | −0.10863323 | −0.82855121 to +0.65244889 |
| chrF | −0.05912256 | −0.63263025 to +0.50475097 |

All mean differences are slightly negative, but all intervals cross zero, so this does not establish a stable regression. The [main half-rate report](../sft-expanded-expanded_lr2p5e6-20260923/README.md) compares it with DeepSeek. Five analysis-file hashes, two source hashes, all 200 aligned rows, 21 groups and 2,000 finite paired differences were verified. This is repeatedly viewed development data with unadjusted intervals; final test/challenge remain unused.
