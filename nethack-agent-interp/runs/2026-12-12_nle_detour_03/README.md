# Same target, different first step

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

[Working paper with English abstract](outputs/paper.pdf) · [Offline case viewer](outputs/review.html) · [Manuscript](paper.md) · [Protocol](inputs/protocol.md) · [Manifest](run-manifest.json)

We held the goal fixed and reversed the optimal first move. None of three constrained policies solved both members of any of the 64 detour pairs. Four-fold family-held-out readouts recovered 97, 103 and 101 optimal choices from 128 observations on Qwen2.5-1.5B, Qwen3.5-4B and Qwen2.5-7B. Both Qwen2.5 sizes were evaluated by replaying the same dsh messages and tools under native JSON templates. No model-size inference is warranted.

On 4B, development-trained residual steering improved the first detour move from 44 to 91 of 128 and failed all 64 straight controls. Directly executing the classifier matched every steered action. Changing only irrelevant gates flipped 45 predictions. The selected head and MLP failed to outperform their matched control reliably. Neither the baseline nor continuous steering descended in eight two-floor trials. The independent unit is a layout family. The tasks use custom, fully visible NLE levels and a fixed direction interface.

## Evidence

- [inputs](inputs/) contains the protocol, model identities, scripts, dsh adapter and viewer source. Local phase locks in this directory record their scope and timestamps. The study was not externally preregistered.
- [outputs](outputs/) includes [statistics](outputs/statistics.json), [per-family contrasts](outputs/per_family.csv), [component results](outputs/localize_test_summary.json), [path controls](outputs/path_effect_summary.json), [irrelevant gates](outputs/gates_summary.json), [mixed training](outputs/mixed.json), [input controls](outputs/interaction.json), [NLE replay checks](outputs/replay_checks.json), [trajectory probes](outputs/route_probe_summary.json) and 56 two-floor trajectories. Ten tensor files are local only.
- [logs](logs/) retains stage logs, an interrupted shell check during editing and the [complete successful rerun](logs/full.log). See the [Chinese guide](README_ZH.md) for additional record links and interpretation.

## Verification

Run from this folder. The first command uses NumPy and the archived local tensors. The second also replays NLE, checks tokenizers and tests the offline viewer in Chromium. Neither runs language model inference. The third command starts inference in a new sibling and refuses to overwrite an existing directory. Set LOCAL_MODEL_ROOT, MLX_PY, TORCH_PY and NLE_PY as needed. The original local runs overlapped. Reproduction serializes them and leaves the new batch for independent review.

```bash
bash inputs/reproduce.sh verify
bash inputs/reproduce.sh full
bash inputs/reproduce.sh new 2026-12-12_nle_detour_replica01
```

[Earlier NLE study](../2026-12-12_nle_causal_01/README.md) · [Factorial study](../2026-12-12_nle_factorial_02/README.md)
