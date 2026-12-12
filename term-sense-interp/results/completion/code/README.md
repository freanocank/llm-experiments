# How we computed the missing scores

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

The scoring script computes the likelihood of each proposed translation. The supervisor schedules the runs and the report script summarizes their output. To check the resulting measurements, see the [verification records](../README.md).

### Candidate scoring

[score_candidates.py](score_candidates.py)

### Job coordination

[supervise.py](supervise.py)

### Report generation

[report.py](report.py)
