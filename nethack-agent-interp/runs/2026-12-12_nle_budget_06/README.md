# Same junction, different time budget

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

[Revised paper and English abstract](outputs/paper.pdf) · [Explore 96 starts](outputs/review.html) · [Text](paper.md) · [Main protocol](inputs/plan.md) · [Manifest](run-manifest.json)

Each filtered NetHack start receives two budgets after a scripted two-key revisit. Under a tight budget, only returning along the goal axis preserves reachability. With two extra moves, the prompt favors exploring a fresh cell. Returning can still reach the goal under the longer budget.

- A [Study 05 reanalysis](outputs/paired05.md) separates entering a new cell from preserving a feasible path. Only 8 of 27 eligible choices could have changed reachability.
- In 96 starts, changing the budget digit never switched Qwen3.5-4B between returning and exploring. None of the [four planned contrasts](outputs/primary.md) passed Holm adjustment. [Screening](outputs/wild_seeds.json) retained 96 distinct goal-marked views but 95 underlying local terrains. Removing either repeated terrain left the main counts at 0 and 2 of 95. See [raw proposals](outputs/decisions.jsonl).
- An [axis convention change](outputs/axes.json) that left every coordinate unchanged made the model choose west in all 16 vertical-goal cases. On [another 16 cases](outputs/orthogonal.json) the same input effect replicated, and a layer-24 state swap produced 11 west choices. No such choice preserved feasibility. See [linear probes](outputs/probe06.md) and [budget interventions](outputs/swap_summary.json).
- In [three local dsh models](outputs/replica_report.md), explicit reachability labels had their largest effect on Qwen2.5-7B. It satisfied both preferences on 18/32 pairs in each of two sets. A lookup indexed by prompt condition, target direction and distance predicted 126/128 [held-out choices](outputs/holdout_report.md).
- The [follow-up trajectories](outputs/follow_summary.json) and [four forced directions](outputs/bridge_summary.json) isolate first-move consequences under one fixed 4B continuation. Even perfect first moves gave only 16/32 tight-budget arrivals. This is a constrained navigation task. The model comparisons cover first decisions and a shared continuation. [Related work](outputs/related.md) gives the relevant scope.

## Reproduction

Run from here with assertions on. All three checks were run locally.

```sh
bash inputs/reproduce.sh verify
bash inputs/reproduce.sh full
python3 -B inputs/audit_archive.py
```

[Offline checks](logs/verify.log) require Python 3.11+, NumPy, the local tensors and pinned Study 04 and 05 dependencies. [Full checks](logs/full.log) add NLE 1.3.0 screening and continuation replay, file and token verification and offline Chromium tests. Two archives store 768 local BF16 vectors. The read-only audit also checks the inventory.

Use `bash inputs/reproduce.sh new 2026-12-13_nle_budget_repeat01` for a fresh sibling with dsh, Node, macOS Metal, MLX, PyTorch MPS and the local [model configuration](inputs/config.json). Override LOCAL_MODEL_ROOT, NLE_PY, MLX_PY and TORCH_PY as needed. The holdout protocol asserts historical 7B counts and group statistics. Runtime drift may stop a strict repeat. A second from-scratch acquisition was not run. The paper, related work and archive audit apply to the original batch. Render on a copy to preserve its hashes.

[Study 05](../2026-12-12_nle_recovery_05/README.md) · [Reports](../../reports/README.md) · [Project](../../README.md)
