# 7B with FP32 on MPS

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The 7B process exited with code 139 while loading the model on the Mac GPU. The log ends before the first score and gives no cause for the exit.

We had planned to check whether reusing earlier calculations changed the next-token scores for the sentence about a bank.

[Plan](protocol.json) · [Reason for stopping](failure.json)

[All diagnostics](../README.md)
