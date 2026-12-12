# How far apart were the two 7B calculations?

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The largest BF16 error was 0.640625. FP16 produced a nonnumeric result (NaN). Both failed the original check.

The test used one financial sense of bank. It held the continuation prefix fixed and compared cached scores with a fresh calculation.

[Plan](protocol.json) · [Records](results.jsonl) · [Summary](summary.json)

[All diagnostics](../README.md)
