# 7B entirely on CPU in FP32

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

We tried loading all of the 7B model on the CPU in full precision. When loading stopped, the machine had 8.77 GiB of available memory and was using 16.53 GiB of swap.

No scores had been calculated. The plan allowed a smaller model, so the next attempt used 1.5B.

[Plan](protocol.json) · [Reason for stopping](failure.json)

[All diagnostics](../README.md)
