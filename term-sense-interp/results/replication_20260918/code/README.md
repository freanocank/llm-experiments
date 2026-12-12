# How prompts were kept comparable

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

The preparation script pairs each term with everyday and game sentences. The program for one configuration saves the actual token IDs and the first line of each answer. For the order in which the models and formats were tested, see `run_series.py`. Compare [the saved responses](../runs/README.md) to check what changed.

### Prepare sentences

[prepare.py](prepare.py)

### Run one configuration

[run.py](run.py)

### Run the series

[run_series.py](run_series.py)
