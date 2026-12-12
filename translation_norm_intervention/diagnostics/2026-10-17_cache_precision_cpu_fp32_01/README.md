# 7B entirely on CPU in FP32

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Loading stopped before scoring. Available memory was 8.77 GiB and swap usage was 16.53 GiB. The next attempt used the planned 1.5B fallback.

The test used one financial sense of bank. It held the continuation prefix fixed and compared cached scores with a fresh calculation.

[Plan](protocol.json) · [Reason for stopping](failure.json)

[All diagnostics](../README.md)
