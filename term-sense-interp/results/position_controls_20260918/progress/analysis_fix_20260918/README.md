# analysis_fix_20260918 — Sub-batch or supporting material for the owning experiment; see its local file descriptions

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Sub-batch or supporting material for the owning experiment; see its local file descriptions.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Files in this directory

- [analyze.py](analyze.py) — Recompute metrics and checks for its owning batch.

- [reason.json](reason.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `issue`, `repair`, `old_analyzer_sha256`.

- [validation.json](validation.json) — Saved validation checks/results, not a newly executed validation. Fields include: `complete`, `passed`, `errors`, `observations`, `patches`, `vectors`.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

Read these materials with the owning experiment's plan, sources and report. This README is later-added directory documentation, not a record of rerunning or validating results.

[Return to the parent guide](../README.md)
