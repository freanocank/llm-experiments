# How far apart were the two 7B calculations?

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Both 7B settings failed the precision check. The largest BF16 error was 0.640625, and FP16 returned an invalid value (NaN).

We used the banking example, held the generated text fixed and compared the next-token scores from cached and fresh computations.

[Plan](protocol.json) · [Records](results.jsonl) · [Summary](summary.json)

[All diagnostics](../README.md)
