# Shared experimental project assets

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Seventeen candidate terms and three conservative style instructions, derived exclusively from the 1006-row SFT training split. This is an experimental convention sheet, not the project team’s approved glossary. Recorded variants are retained. No few-shot examples enter the prompt.

All six systems receive the exact same complete suffix in condition 1. Condition 0 and training remain unchanged. Validation and test answers were not used to construct these assets. Occurrence counts describe surface co-occurrence, not terminology accuracy.

- [manifest.json](manifest.json) — Source split and immutable file hashes.
- [prompt_suffix.txt](prompt_suffix.txt) — The exact common suffix.
- `glossary.local.json` — Candidate variants, evidence IDs and unmatched occurrences.
- `evidence.local.json` — Training examples and excluded ambiguous candidates.
- [prepare_shared_project_assets.py](prepare_shared_project_assets.py) — Frozen preparation code.

[Parent](../README.md)
