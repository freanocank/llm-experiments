# Which feed-forward units did we silence?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

For each loop, `discover` in `components.py` measures activity over the 30 input tokens before the second copy begins and the 30 tokens starting there. It records 18,944 values per block in 28 blocks, just before the output projection (`down_proj`).

`select_candidates` sets aside one answer, averages the changes in the other two and ranks units by the increase in activity. The test then sets 128 or 1,024 of those units to zero in the held-out answer. The [selection files](../results/README.md) list each block and coordinate.

The random controls use the same number of other units per block. See the [precision audit](../precision_audit/README.md) for the difference between a requested change and the change actually applied.

- **Selection and intervention**  [components.py](components.py) · [run.py](run.py)
- **Controls and precision**  [test_controls.py](test_controls.py) · [audit_energy_precision.py](audit_energy_precision.py)
- **Analysis and report**  [analyze.py](analyze.py) · [build_report.py](build_report.py)

[Feed-forward unit experiment](../README.md)
