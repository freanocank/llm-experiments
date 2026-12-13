# Why did the pilot stop after eight maps?

[English](README.md) | [中文](README_ZH.md) · [NetHack](../README.md) / `configs/`

<!-- directory-readme: v1 -->

The maps came in four mirror pairs. If the correct exit was on the left in one map, the mirrored map put it on the right. Qwen3.5-4B submitted eight valid directions and got five right. But it got **both maps right in only one pair**. The [pilot plan](pilot.json) required at least three complete pairs and eight valid calls before moving on to the handoff test. [Read the eight replies](../runs/2026-12-12_qwen35_4b_mirror_01/README.md).

## What did the model see?

Each [map](../data/cases/directions.jsonl) came with a question and one tool, `propose_action`, in a fresh conversation. The agent had no access to IDs, answers, files or other tools. We scored its first proposal without sending it to the game. A missing or malformed call counted as a failure.

The next part would have asked the model to write a single command without tools in each of [four handoff scenarios](../data/cases/README.md). The pilot stopped before that stage.

## How was the pilot run?

The dsh agent ran locally and communicated over standard input and output. It loaded [Qwen3.5-4B MLX 4-bit](https://huggingface.co/mlx-community/Qwen3.5-4B-MLX-4bit/tree/main) from `LOCAL_MODEL_ROOT` (default `~/Models`). The setup checks covered the model revision, chat template, tool parsing and whether thinking was disabled. The pilot used no remote fallback.

The records pair the request, tool definition and first reply with the parsed action or error. They also identify the model, template, sampling settings and agent software.

Only the 4B model took this test. We also considered [Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B) and [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B). The latter uses sparse activation. Its [4-bit MLX files](https://huggingface.co/mlx-community/Qwen4-35B-A3B-4bit/tree/main) occupy about 32.2 GB on disk. Peak memory during inference would need a separate measurement.
