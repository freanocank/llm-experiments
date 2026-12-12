# Checkpoints · D run with COMET over 50 groups

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

D starts from supervised weights with a diversity reward weight of 0.2. Each group contains four translations of the same source. Their scores guide an update. The run saved parameters at group 50. This short run tested the training procedure. It cannot establish a translation gain.

The public directories list checkpoints and configurations. Weights remain local. A configuration alone cannot load this model.

- [Check training and run status](../../runs/2026-09-22_grpo_smoke_d_02/README.md)
- [Checkpoint selection](selection.json)
- [step-0050](step-0050/)

[Back to the parent guide](../README.md)
