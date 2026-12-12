# How a small change rounded to zero

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

We replayed one control from the *craft* prompt with no examples, 1,024 selected units and random seed 619. At step 84 in block 14, the target change had a magnitude of about 0.000148. After the values were written back in BF16 precision, the measured change was zero.

That is a 100% relative error for this block. Yet when we combined all layers at each position, the largest relative error was under 0.18%. A check on the combined value alone would have missed the discrepancy.

The replay reproduced all 96 generated tokens. The audit covered this one mismatch in the [random controls](../README.md).

- **Replay summary and code**  [summary.json](summary.json) · [execution_code.py](execution_code.py)
- **Combined and per-layer measurements**  [global_position_norms.jsonl](global_position_norms.jsonl) · [layer_position_norms.jsonl](layer_position_norms.jsonl)

[Feed-forward unit experiment](../README.md)
