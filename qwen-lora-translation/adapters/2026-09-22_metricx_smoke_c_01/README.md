# Checkpoints · C run with MetricX over 50 groups

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

C starts from supervised weights without a diversity reward. Each group contains four translations of the same source. Their scores guide an update. The run saved parameters at group 50. This short run tested the training procedure. It cannot establish a translation gain.

The public directories list checkpoints and configurations. Weights remain local. A configuration alone cannot load this model.

- [Check training and run status](../../runs/2026-09-22_metricx_smoke_c_01/README.md)
- [Checkpoint selection](selection.json)
- [step-0050](step-0050/)

[Back to the parent guide](../README.md)
