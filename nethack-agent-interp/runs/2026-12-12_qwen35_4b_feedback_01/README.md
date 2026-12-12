# Can one round of feedback correct a blocked move?

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

**Completed and verified.** Local Qwen3.5-4B MLX 4-bit in DeepSeek Harness proposed one step on 16 new 7×7 grids. Each grid has exactly one open cardinal neighbor. The check runs against the synthetic grid. No live game command was sent.

| Treatment | Open step | Would hit wall | No movement | Generations for that policy |
|---|---:|---:|---:|---:|
| First proposal | 8 | 6 | 2 | 16 |
| Block a wall and stop | 8 | 0 | 8 | 16 |
| Block, report a wall and allow one retry | 8 | 0 | 8 | 22 |
| Block, acknowledge receipt and allow one retry | 8 | 0 | 8 | 22 |

The first two rows are deterministic counts on the same proposals. The wall branch ran in the original session. Neutral review replayed the identical first response in a fresh process. The two retry prompts differ only in tool feedback. The whole study generated 28 responses, including the 16 shared first responses. Neutral review only covers the six first attempts pointing at a wall. Both retry policies check the second proposal before accepting it.

All six explicit warnings elicited a different wall. All six neutral prompts elicited the original direction. Four of the six target directions were west. Uniform guessing over the remaining three directions would yield two successes in expectation. This is a mathematical reference only. The four layouts each have four related rotations. These data cannot determine long-run play or the effect of model size.

Two responses failed the prior full-response parsing rule. One hit the length cap and one included prose before the correct call. A post-hoc suffix parser counted 9/16 first steps as correct on the same text. The primary result stays at 8/16.

## Evidence

- [Plan](inputs/plan.md) · [Layouts](inputs/maps.py) · [Prompts](inputs/cases.jsonl) · [Configuration](inputs/pilot.json)
- [Tool feedback](inputs/agent.mjs) · [Runner](inputs/run.py) adapted from [the original pilot](../2026-12-12_qwen35_4b_mirror_01/README.md) · [Manifest and hashes](run-manifest.json)
- [Console](logs/console.txt) · [Raw decisions](outputs/decisions.jsonl) · [Verification](logs/verification.json) · [Verifier](inputs/verify.py)
- [Post-hoc parser and token counts](rescore.py) · [Results](logs/rescore.json)

Run the first two commands in this directory for a read-only check with the standard library. The third also checks tokenization using local files. Use a new batch for regeneration. The working tree was dirty, so the recorded input hashes identify the exact running code.

~~~sh
python3 -B inputs/verify.py
python3 -B rescore.py
HF_HUB_OFFLINE=1 ~/venvs/mlx-vlm/bin/python -B inputs/verify.py --tokenizer
~~~
