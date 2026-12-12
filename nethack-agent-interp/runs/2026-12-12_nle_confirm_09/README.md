# Study 09 · Do goals still affect scores when actions follow a coordinate legend?

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

[Room-level results](outputs/results.md) · [Signed margins](outputs/directional.md) · [Label reversal](outputs/swap.md) · [Manifest](run-manifest.json)

## Findings

The [locally fixed protocol](inputs/plan.md) tests an exploratory finding from Study 08 on 24 new NLE starts. Equivalent descriptions of an axis perpendicular to the goals changed the action in 47/48 comparisons. Changing the requested goal did so in 5/48. Replacing the coordinate sentence with an equally long statement about labels raised correct first moves from 0/48 to 28/48. Both one-sided sign tests used rooms as units and passed Holm correction (each adjusted p = 2.38 × 10⁻⁷). Only 6/24 rooms were correct for both targets. A length-matched statement about the game starting also yielded 28/48.

For room v00 the two targets lie north and south. With the original sentence, the north-minus-south logit was +0.625 for A and −0.375 for B. East scored 24 on both requests and won twice. Reversing the equivalent coordinate wording made west win twice.

The [post hoc control](inputs/swap_plan.md) crossed requested letters with their positions in the same rooms. The average goal-aligned margin shift across both layouts was positive in all 24 rooms. Both layouts individually showed a positive shift in 15 rooms. Only 2/96 proposals were correct and 94/96 followed the mentioned direction. All 48 repeated original inputs reproduced the four scores and action exactly. A fixed additive letter preference alone cannot explain this interaction. It could involve layout or label matching. The control reuses these rooms and provides no independent test of a neural circuit.

## Scope and reproduction

We screened 1,892 NLE starts and replayed 192 routes. A/B markers are experimental. Only eight rooms have a central 5×5 patch unseen in Studies 04–08. All 24 have distinct 9×9 observations. The local dsh Agent made 384 proposals for 336 different inputs, including 240 main calls, 48 plain controls and 96 additional calls. Qwen3.5-4B MLX 4-bit chooses among four direction tokens at O17 after fixed O1–O16. One-based target, direction and sign positions are (317,319,322) or (322,315,318). These are controlled first steps with one template. Full gameplay, free decoding and training effects were outside the design. The earlier [Study 08 primary results](../2026-12-12_nle_decisions_08/outputs/observations.md) remain unchanged.

- `inputs/` stores protocols, configuration, harness and analysis scripts. `outputs/` holds locks, observations, receipts and statistics. `logs/` includes validations before and after the extension.
- Run `bash inputs/reproduce.sh verify` from this directory with Python 3.14 and SciPy. An independent standard-library implementation checks all 240 primary receipts and exact tests. Run `python3 -B inputs/audit_archive.py` for file hashes and seven upstream dependencies.
- `bash inputs/reproduce.sh full` adds NLE 1.3.0 screening, route replay, local file hashes and retokenization. It does not repeat inference. Set NLE_PY, MLX_PY and LOCAL_MODEL_ROOT if needed.
- `bash inputs/reproduce.sh new 2026-12-12_nle_confirm_repeat01` runs fresh inference in an unused sibling directory with Node, dsh, MLX and Metal. The original evidence stays intact.
