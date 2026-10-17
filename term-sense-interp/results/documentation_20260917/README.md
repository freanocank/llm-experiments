# documentation_20260917 — Saved teaching demonstrations and document migration checks

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Saved teaching demonstrations and document migration checks.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Files in this directory

- [ace_full_prompt.txt](ace_full_prompt.txt) — Text notes, templates or execution material.

- `before_documents.zip` — Packaged archive kept locally.

- [build_guide.py](build_guide.py) — Script; purpose quoted from its module description above..

- [final_validation.json](final_validation.json) — Saved validation checks/results, not a newly executed validation. Fields include: `verified_at`, `moved_files`, `entry_snapshots`, `original_document_archive_verified`, `protected_existing_files_unchanged`, `learning_programs`.

- [hidden_state_demo.json](hidden_state_demo.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `kind`, `captured_at`, `term`, `condition`, `prompt`, `prompt_token_count`.

- [hidden_state_demo.stderr.txt](hidden_state_demo.stderr.txt) — Saved error/diagnostic output.

- [hidden_state_demo.stdout.txt](hidden_state_demo.stdout.txt) — Saved standard output.

- [migration.json](migration.json) — Pre/post-move paths, file counts and byte-integrity records. Fields include: `executed_at`, `records`, `link_updated_files`, `protected_file_count`, `protected_files_unchanged`, `original_bytes_archive`.

- [organize.py](organize.py) — Script; purpose quoted from its module description above..

- [protected_before.json](protected_before.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `scripts/demo_layers.py`, `scripts/terms_clean.py`, `scripts/terms.py`, `scripts/archive_04_patch_v1.py`, `scripts/22_freegen_summary.py`, `scripts/_run_guard.py`.

- [token_scores_20260918.json](token_scores_20260918.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `kind`, `captured_at`, `source_record`, `source_record_sha256`, `term`, `condition`.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

Read these materials with the owning experiment's plan, sources and report. This README is later-added directory documentation, not a record of rerunning or validating results.

[Return to the parent guide](../README.md)
