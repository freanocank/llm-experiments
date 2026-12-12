# How we hid parts of the generated text

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

`blocked_positions` in `routing.py` selects the tokens each layer can no longer attend to. The `loop` condition hides history from the first repetition up to, but excluding, the current token. The controls hide equally many earlier positions. Every condition leaves the current token and position zero visible.

`restore_phase` lets attention read one position from each earlier copy again. The [head experiment](../head_followup/code/README.md) runs a narrower version of the test on selected heads.

- **Mask definitions and tests**  [routing.py](routing.py) · [test_routing.py](test_routing.py)
- **Execution, analysis and reporting**  [run.py](run.py) · [analyze.py](analyze.py) · [build_report.py](build_report.py)

[Mechanism study](../../README.md)
