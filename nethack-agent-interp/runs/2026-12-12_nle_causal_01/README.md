# Who chooses the next move?

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

[Working paper with English abstract](outputs/paper.pdf) · [Manuscript](paper.md) · [Plan](inputs/protocol.md) · [Primary results](outputs/statistics.json) · [Run receipt](run-manifest.json)

**Completed and checked.** On 64 selected NetHack starts, a single residual replacement raised the target-versus-opposite logit margin in all pairs. It corrected 17 first actions but added only one five-key arrival. That gain depended on tie-breaking. This study concerns short navigation tasks only.

## Evidence

- [Inputs](inputs/) include the engine adapter, dsh policy, patching, analysis and [reproduction script](inputs/reproduce.sh). [Primary lock](freeze.json) preceded held-out model inference. [Route lock](routes-lock.json) pins the rollout code. [Exploration lock](adjacent-lock.json) followed observation of the first-step bias.
- [Outputs](outputs/) and [logs](logs/) preserve observations and stage records. Development d00–d07 and test t00–t63 appear in [fixtures](outputs/fixtures.jsonl). See [exclusions](outputs/exclusions.jsonl) and [NLE checks](outputs/engine_checks.json).
- [Proposals](outputs/policy.jsonl) use id and condition. The [free audit](outputs/free.jsonl) covers 16 test starts. The [secondary model](outputs/replica_summary.json) only scores matched prompts offline.
- [Patch records](outputs/patch.jsonl) use id, recipient and kind. Vectors are fingerprinted. Full vectors require rerunning inference. [Supplementary intervals](outputs/patch_summary.json) use another bootstrap seed. Primary numbers follow the plan.
- Join [branches](outputs/branches.jsonl) to [paths](outputs/paths.jsonl) by id and first. Paths can be shared. From step two, continuation hashes refer to [agent calls](outputs/continuations.jsonl). [Scripted controls](outputs/scripted.jsonl) are separate.
- [Tie sensitivity](outputs/sensitivity.json) is post hoc. [Target relocation](outputs/adjacent_summary.json) uses another 64 starts. Neither adds primary tests.

## Reproduction

From this directory, run the first command for a model-free audit with Python 3.11+, NumPy and SciPy. The second also uses NLE and local tokenizers to replay all trajectories. The last performs fresh inference in an unused sibling directory only.

```bash
bash inputs/reproduce.sh verify
bash inputs/reproduce.sh full
bash inputs/reproduce.sh new 2026-12-12_nle_causal_02
```

Set MLX_PYTHON, NLE_PYTHON, TORCH_PYTHON and LOCAL_MODEL_ROOT as needed. Full runs require Metal, Node, dsh, local [4B](inputs/config.json) and [1.5B](outputs/replica_summary.json) weights, and the sibling mirror pilot. The runner serializes stages originally run partly in parallel. Review and seal a fresh run separately. Weights, virtual environments and system dependencies are external. Printing uses markdown-it-py, Playwright and Chinese fonts. Preserve the sealed PDF.
