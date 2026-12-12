# Why did the second C run stop?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

An input exceeded the COMET limit. Scoring only the prefix would have omitted part of the text, so the run stopped. It produced no final model for comparison.

- [Check run status and file identities](run-manifest.json)
- [Inputs and settings](inputs/)
- [Run logs](logs/)
- [Where execution stopped](logs/failure.txt)
- [Follow-up diagnosis](logs/postmortem.json)
- [Length checks](../2026-09-22_grpo_overflow_audit_01/README.md)

[Back to the parent guide](../README.md)
