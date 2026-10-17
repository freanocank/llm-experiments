# D partial training curves

English | [中文](README_ZH.md)

Immutable partial snapshot from complete log lines while training continues. Training loss or reward is not translation quality; through 274 steps/groups. Independent 200-row COMET/BLEU reports establish translation quality. All 4 file hashes and image rendering were checked.

<!-- directory-readme: v1 -->

| File | Purpose |
|---|---|
| [manifest.json](manifest.json) | File hash manifest |
| [plot_metricx_progress.py](plot_metricx_progress.py) | Plot source copy |
| [train_steps_snapshot.jsonl](train_steps_snapshot.jsonl) | Frozen partial logs and validation snapshots |
| [training-progress.png](training-progress.png) | Training figure |
| [training-progress.svg](training-progress.svg) | Training figure |
