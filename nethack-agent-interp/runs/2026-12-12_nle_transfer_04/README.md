# Can an Agent detour on a new map?

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

[Working paper with English abstract](outputs/paper.pdf) · [Case explorer](outputs/review.html) · [All 15 research questions](outputs/guide.md) · [Protocol](inputs/transfer_plan.md) · [Manifest](run-manifest.json)

A supervised controller for Qwen3.5-4B reproduced 91/128 first steps on the old detours. Its accuracy on new centered layouts was 64/128 and fell to 54/128 after translation. The model followed all 256 injected directions. Only one of 239 untied decisions changed after removing the decoder subspace. No planned family contrast passed Holm correction.

A post hoc floor-count rule solved all seven-step cases. A separate row- and column-preserving challenge produced only one fully correct reversal pair out of 32 under steering. [Cross-model results](outputs/replication.json), [all tool orders](outputs/order.json), [natural rooms](outputs/wild_results.md), [loop detection](outputs/loop_report.md), [pit feedback](outputs/memory_end_report.md), [reward trade-offs](outputs/tradeoff_report.md) and [search budgets](outputs/search_budget.md) use different denominators. No full-game or closed-model benchmark is claimed.

Run from this directory with assertions enabled. The archive check uses only the Python standard library. Verification uses local tensors and the pinned study 03 inputs. Full verification also requires NLE, tokenizer environments and Chromium. See [local dependencies and fresh-run instructions](README_ZH.md).

```bash
python3 -B inputs/audit_archive.py
bash inputs/reproduce.sh verify
bash inputs/reproduce.sh full
```

Use [statistics_v2.json](outputs/statistics_v2.json) for transfer. The retained first analysis cross-paired some offset diagnostics. The four primary contrasts were independently recovered. For the tool-order sweep, use order_audit.py. The acquisition logger restored a shared tools object before serializing it. Each actual rendered prompt and token sequence was checked against its sole enum substitution.
