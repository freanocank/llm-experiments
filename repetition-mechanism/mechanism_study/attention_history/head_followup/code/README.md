# How we selected and masked attention heads

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

`head_router.py` ranks heads on repeated random sequences. For a control, `matched_random` draws the same number of other heads from each layer. `run_heads.py` tests both sets on the original loops, either hiding all repeated text or hiding specific positions within it.

The [trial comparison](../head_comparisons.csv) records the first point at which each continuation differed.

- **Head selection and masking**  [head_router.py](head_router.py) · [run_heads.py](run_heads.py)
- **Comparisons across trials**  [analyze_heads.py](analyze_heads.py)

[Attention head experiment](../README.md)
