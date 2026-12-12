# 1.5B under BF16

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Would a smaller model bring the two sets of scores closer together? On the same banking example, the largest difference for 1.5B with BF16 was **0.421875**. That was smaller than the [7B difference](../2026-10-17_cache_precision_01/README.md) but still above the limit of 0.25.

Both calculations used the same text. One reused the attention cache and the other started from scratch.

[Plan](protocol.json) · [Records](results.jsonl) · [Summary](summary.json)

[All diagnostics](../README.md)
