# The first GRPO trial stopped before updating the weights

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The model generated four translations of one source. For at least one token, the log probability computed during training differed from the one recorded during generation by more than 0.05. This triggered the stop rule before the optimizer took its first step.

- [Run manifest and file hashes](run-manifest.json)
- [Inputs and settings](inputs/)
- [Saved outputs](outputs/)
- [Run logs](logs/)
- [Failure log](logs/failure.txt)

[All runs](../README.md)
