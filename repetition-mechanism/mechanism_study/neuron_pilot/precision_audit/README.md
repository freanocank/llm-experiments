# Why did the applied change differ from its target?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Only one condition was replayed. At step 84 in block 14, a small intended change rounded to zero in BF16. A small error across all layers can conceal a mismatch in one layer.

**Check the replay settings and code**

[summary.json](summary.json) · [execution_code.py](execution_code.py)

**Compare overall and per-layer magnitudes by position**

[global_position_norms.jsonl](global_position_norms.jsonl) · [layer_position_norms.jsonl](layer_position_norms.jsonl)

[Back to the parent guide](../README.md)
