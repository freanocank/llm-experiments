# Which scripts produced the figures and report?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The 24 answers are already in [observations.jsonl](../experiment/observations.jsonl). To inspect how we counted repeats, start with [analyze.py](../experiment/analyze.py) and the review script below.

`reproduce.py` copies the study into a new directory. Only its `--run` option loads local models and generates answers. Some archived scripts still use earlier directory names. The [system-message experiment](../system_prompt_crossover_20260919/code/) has its own implementation.

- **Reproduction and output review**  [reproduce.py](reproduce.py) · [review_outputs.py](review_outputs.py)
- **Figures and report**  [plot_results.py](plot_results.py) · [write_report.py](write_report.py)
- **Archived draft and assembly script**  [manuscript.template.md](manuscript.template.md) · [build_deliverables.py](build_deliverables.py)

[Behavioral study](../README.md)
