# precision_audit — Post-run numerical audit of magnitude-matched random controls

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Post-run numerical audit of magnitude-matched random controls.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Files in this directory

- [execution_code.py](execution_code.py) — Script; purpose quoted from its module description above..

- [global_position_norms.jsonl](global_position_norms.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `step`, `target_global_norm`, `actual_global_norm`, `relative_error`.

- [layer_position_norms.jsonl](layer_position_norms.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `block`, `step`, `target_norm`, `actual_norm`, `original_random_norm`, `relative_error`.

- [summary.json](summary.json) — Summary derived from existing records. Fields include: `created_utc`, `record_id`, `arm`, `k`, `generated_sequence_reproduced`, `positions`.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

Read these materials with the owning experiment's plan, sources and report. This README is later-added directory documentation, not a record of rerunning or validating results.

[Return to the parent guide](../README.md)
