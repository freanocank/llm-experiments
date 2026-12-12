# How far apart were the two 7B calculations?

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

We held the answer so far fixed for *She deposited her paycheck at the bank.* Then we compared next-token scores from the attention cache with scores computed from scratch.

The largest difference with BF16 was **0.640625**, above the limit of 0.25. With FP16, the calculation returned an invalid value (NaN). Neither setting passed.

[Plan](protocol.json) · [Records](results.jsonl) · [Summary](summary.json)

[All diagnostics](../README.md)
