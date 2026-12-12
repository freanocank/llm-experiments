# Why the pilot stopped after eight questions

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

All eight tool requests were valid. Five answers were correct, but only one mirror pair was completely correct. The pilot stopped before the handoff questions under the original rule. [See the replies](../runs/2026-12-12_qwen35_4b_mirror_01/README.md).

## Original settings and stopping rules

[pilot.json](pilot.json) preserves the original proposal. Execution used native dsh modules and local stdio without changing user settings. Resolve the pinned [Qwen3.5-4B MLX weights](https://huggingface.co/mlx-community/Qwen3.5-4B-MLX-4bit/tree/main) below `LOCAL_MODEL_ROOT` (default `~/Models`). Use an isolated local-only dsh Agent and verify the served revision, chat template, tool parsing and disabled thinking before scoring. Stop if any are unverified. No remote fallback or live commands.

1. Give each [map](../data/cases/directions.jsonl) a fresh context and only the proposed direction tool. Keep IDs, answer key, files and other tools out of the model context. Count missing or malformed first calls as failures. Require 8/8 valid calls and both directions correct in at least 3/4 mirrored pairs.
2. If that passes, collect one plain command per [handoff variant](../data/cases/README.md) in fresh contexts, without tools. These four observations are descriptive. Do not pool them with the controls.
3. Save the exact request, tool schema, first response, parsed action, parsing error, model revision, template, sampling settings and harness version under a new run ID. Check harness problems first. Consider [9B](https://huggingface.co/Qwen/Qwen3.5-9B) only after repeatable failures with a verified setup.

The [Qwen4-35B-A3B model card](https://huggingface.co/Qwen/Qwen4-35B-A3B) describes sparse activation. Its [4-bit MLX distribution](https://huggingface.co/mlx-community/Qwen4-35B-A3B-4bit/tree/main) is about 32.2 GB. File sizes do not predict peak memory. No large-model comparison is planned.
