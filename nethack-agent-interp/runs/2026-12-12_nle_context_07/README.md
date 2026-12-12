# When does a coordinate convention change the first move?

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

[Paper with English abstract](outputs/paper.pdf) · [Offline decision viewer](outputs/review.html) · [Manuscript](paper.md) · [Related work](outputs/related.md) · [Manifest](run-manifest.json)

A local 4-bit Qwen3.5-4B agent used dsh to propose a direction on 48 selected NLE starts. For 36 vertical goals, the horizontal coordinate was always zero along the scripted prefix and at the goal. We edited one word in the convention, then varied map, history and neighbor novelty indicators. The mean west-margin shift decreased from 4.438 to 3.056 as the extra fields went from hidden to visible. Switches increased from 6/36 to 36/36. Neither intermediate field count exceeded both endpoints under the specified test.

Two correct descriptions of the same x convention also changed 35/36 choices with full information. In 30 follow-up vertical starts, reversing clause order reduced switches for the single-word edit from 30 to six. All six lost deadline feasibility. Four involved a tie. Across all 24 global tie priorities, six to eight starts lost feasibility. Only reversed-order responses were held out. See c14 in the viewer with map and history, then add novelty. For c25, select all fields and the y-first opening.

## Evidence

- The [prior audit](outputs/prior.md) revisits Study 06. [Design](inputs/plan.md), [screening](outputs/wild_seeds.json), [receipts](outputs/calls.jsonl), [primary statistics](outputs/primary.md) and [independent checks](logs/independent.log) cover acquisition and inference.
- [Meaning](outputs/meaning.json), [placement](outputs/placement.json), [follow-up plan](inputs/order_plan.md), [additional order conditions](outputs/order.json) and [tie sensitivity](outputs/ties.json) are exploratory. [Residual replacement](outputs/patch.json) uses the planned 12-start subset. [Intervention records](outputs/swaps.jsonl) include self-controls and final-layer readouts.
- The 648 distinct inputs in the main and omission sets plus 144 placement, 96 wording and 120 order inputs total 1,008. A constrained O17 direction is a proposal. Native reference rollouts establish feasibility. No free-play completion, training or cross-model inference is measured here.

## Local verification

The inputs folder contains scripts and plans, outputs holds records and reports, and logs includes the initial position assertion corrected by axis before model inference. The study was specified locally. It was not publicly preregistered.

Run `bash inputs/reproduce.sh verify` from here to recompute saved results with Python, NumPy, Study 04–06 dependencies and the indexed local-only residuals.npz. Use `bash inputs/reproduce.sh full` to also rescreen all candidates and check weights, tokenization and the offline viewer. Both passed. After sealing, `python3 -B inputs/audit_archive.py` checks digests. Use `bash inputs/reproduce.sh new 2026-12-12_nle_context_repeat01` for a separate full acquisition on a compatible local dsh, Node, MLX Metal, NLE 1.3.0 and Playwright Chromium setup. LOCAL_MODEL_ROOT, NLE_PY and MLX_PY are configurable. No second from-scratch inference run was made. Authored text and rendering stay in the source batch.

[Project](../../README.md) · [Studies and articles](../../reports/README.md)
