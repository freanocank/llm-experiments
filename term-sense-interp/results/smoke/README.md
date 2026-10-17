# smoke — Small technical smoke-run records

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Small technical smoke-run records.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Files in this directory

- [smoke15b.jsonl](smoke15b.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`.

- [smoke15b_meta.json](smoke15b_meta.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `model`, `device`, `dtype`, `n_layers`, `units`, `lens_selfcheck_max_abs_diff`.

- [smoke7b.jsonl](smoke7b.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`.

- [smoke7b2.jsonl](smoke7b2.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`.

- [smoke7b2_meta.json](smoke7b2_meta.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `model`, `device`, `dtype`, `n_layers`, `units`, `loader`.

- [smoke7b_meta.json](smoke7b_meta.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `model`, `device`, `dtype`, `n_layers`, `units`, `loader`.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

Read these materials with the owning experiment's plan, sources and report. This README is later-added directory documentation, not a record of rerunning or validating results.

[Return to the parent guide](../README.md)
