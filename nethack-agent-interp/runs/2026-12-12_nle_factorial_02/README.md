# Why choose south when the target is north?

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

[Offline case viewer](outputs/review.html) · [Working paper with English abstract](outputs/paper.pdf) · [Source](paper.md) · [Per-goal data](outputs/per_goal.csv) · [Per-map data](outputs/per_map.csv) · [Primary statistics](outputs/statistics.json)

On 48 new NLE starts with four targets per map, the held-out L24/O16 readout predicted 192/192 single-marker directions. The agent got 80/192 first moves right. With two markers, the same readout got both instructions right on 148/192 displays, versus 5/192 for the agent. Subtracting direction means estimated on 12 development maps improved actual two-key arrivals from 78 to 116. The readout never controlled gameplay. These are short navigation tasks.

## Evidence

- [inputs](inputs/) contains the [main plan](inputs/protocol.md), model identity, prompts, dsh code, NLE adapter, probes, statistical checks and report scripts. [outputs](outputs/) contains raw rows, local tensors, checks, summaries and reports. [logs](logs/) and [manifest](run-manifest.json) preserve stage records and digests.
- [Main lock](freeze.json) precedes held-out policy inference. Separate [engine](execute-lock.json), [patch](transfer-lock.json) and [probe](probe-lock.json) locks precede execution. Local versioning only. Follow-ups have their own [offset sensitivity](robustness-lock.json), [subspace plan](subspace-plan-lock.json) and [code](subspace-lock.json), [cross-task plan](binding-probe-plan-lock.json) and [code](binding-probe-lock.json), and [camera](camera-lock.json) receipts.
- Inspect [starts](outputs/maps.jsonl) and [exclusions](outputs/sample_exclusions.jsonl). d00–d11 are development. t00–t47 are test clusters. [Neutral](outputs/neutral.jsonl), [compact](outputs/compact.jsonl), [free](outputs/free.jsonl) and [shifted](outputs/camera.jsonl) rows use id and goal. [Cue trials](outputs/factorial.jsonl) add hint. For [dual markers](outputs/binding.jsonl), invert the X target to pair the same screen across instructions.
- [Second proposals](outputs/steps.jsonl) add first. [Commands](outputs/commands.jsonl) and [executions](outputs/executions.jsonl) add arm. Match exact actions to [enumeration](outputs/feasibility.jsonl). [Offsets](outputs/calibration.json) use [development data](outputs/dev.jsonl) only.
- [Patch](outputs/transfer.jsonl) and [subspace](outputs/subspace.jsonl) records add kind. [Original](outputs/probe.json), [cross-task](outputs/binding_probe.json) and [camera](outputs/camera_probe.json) readouts share map-held-out folds. [Reweighting](outputs/robustness.json), [mixed policies](outputs/decomposition.json) and [template overlap](outputs/layout_check.json) are secondary.

## Reproduce

Run from this directory. The first command uses archived local tensors, NumPy and SciPy. The second also runs NLE and tokenization. Neither performs model inference. The third checks the offline page in Chromium. The final command performs fresh inference in a new, unused sibling directory.

```bash
bash inputs/reproduce.sh verify
bash inputs/reproduce.sh full
python3 -B inputs/check_review.py
bash inputs/reproduce.sh new 2026-12-12_nle_factorial_03
```

Use MLX_PYTHON, NLE_PYTHON and LOCAL_MODEL_ROOT to override paths. Fresh runs require Metal, local [weights](inputs/config.json), dsh, Node, NLE 1.3.0 and the two map archives of the [first study](../2026-12-12_nle_causal_01/README.md) for deduplication. The script serializes stages that originally ran partly in parallel. Review and archive new results separately. BF16 vectors are stored as little-endian uint16 bits in three local-only NPZ files. The paper uses markdown-it-py, Playwright and Chinese fonts.
