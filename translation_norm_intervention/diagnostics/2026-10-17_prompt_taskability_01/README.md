# Why add spaces inside brackets?

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

We wanted to change the vector for one word at a single token position. Putting a bracket immediately before the word removed its leading space. The tokenizer then split some target words into several tokens. We caught the mismatch before running the model.

The [next test](../2026-10-17_prompt_taskability_02/README.md) kept a space inside each bracket.

[Reason for stopping](failure.json) · [Plan](frozen-plan.json) · [Original script](frozen-code.py)

[All diagnostics](../README.md)
