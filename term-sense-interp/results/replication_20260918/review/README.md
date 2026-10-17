# review — Review cases, labels and assessment rules

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Review cases, labels and assessment rules.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Files in this directory

- [anonymous_cases.jsonl](anonymous_cases.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `case_id`, `term`, `sentence`, `answer_first_line`, `first_line_complete`, `criterion`.

- [labels.json](labels.json) — Output-review labels; reviewer identity and rules are in the batch method file. Fields include: `e894040f78f1c39c`, `dadae5302027066c`, `b23b03981186a004`, `f5736351fd768a1d`, `ebf58e939cf8d09e`, `584f49d342956e27`.

- [method.json](method.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `created_utc`, `method`, `scope`, `labels_sha256`, `rubric_sha256`, `uncertainty_policy`.

- [private_join.jsonl](private_join.jsonl) — Internal mapping from anonymous review IDs to original cases. Fields include: `case_id`, `variant`, `record_id`, `source`.

- [判读说明.md](%E5%88%A4%E8%AF%BB%E8%AF%B4%E6%98%8E.md) — Explanatory, analytical or historical document; consult its directory and text.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

Read these materials with the owning experiment's plan, sources and report. This README is later-added directory documentation, not a record of rerunning or validating results.

[Return to the parent guide](../README.md)
