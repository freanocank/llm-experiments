# Moving vocabulary computation to CPU

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The run stopped while waiting for a transfer between the GPU and CPU. The [failure log](failure.json) says zero records were scored. The [results file](results.jsonl) contains two rows, both for the unmodified model.

One row compares the scores before the first answer token. The other compares them after token `100358` (银行, *bank*). The largest differences were 0 and about 0.0000601. Both were below the 0.25 limit.

The [plan](protocol.json) also called for halving and doubling a vector at layer 15. Neither condition has a saved result, so we cannot tell whether this setup would have passed the full check.

[All diagnostics](../README.md)
