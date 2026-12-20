# How does selection change the sample?

English · [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Among 17,921 eligible ChatGPT messages written by one person, 18.96% contained a question mark. That rose to 20.35% among the 806 selected messages. Matching by quarter and length band gave a different baseline of 27.31%. The selected sample fell 6.96 percentage points below it. This is a comparison within one archive and one selection workflow.

[Chinese report](README_ZH.md) · [Methods and field definitions](METHODS.md) · [Grouped statistics](summary.json) · [Follow-up controls](factors/README.md)

The public summary retains the feature order, length bands, seed, resampling count and group statistics from the original audit. It omits archive administration records, raw messages, thread identifiers and per-message judgments. The original selection pipeline and its input data remain private.

Run these checks here with Python 3.11+ and NumPy 2.x. The tests exercise the screening functions in `snapshot.py`, sampling functions in `analyze.py` and the saved estimates. They cannot regenerate the private sample.

```sh
python3 -B -m unittest -v test_analysis
python3 -B factors/verify_results.py
python3 -B factors/full_thinking/checks.py
```
