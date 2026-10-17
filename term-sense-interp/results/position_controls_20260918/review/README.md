# review — Review cases, labels and assessment rules

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Review cases, labels and assessment rules.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Files in this directory

- [anonymous_cases.jsonl](anonymous_cases.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `case_id`, `term`, `sentence`, `answer_first_line`, `first_line_complete`, `criterion`.

- [labels.json](labels.json) — Output-review labels; reviewer identity and rules are in the batch method file. Fields include: `b405762aa080c9fe`, `720bef047711bb0a`, `793dfecb9edb9fc8`, `b15f795f16af54ec`, `4a4686479c0a27b2`, `7c55319ae6f5faea`.

- [method.json](method.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `status`, `independent_human_review`, `reviewed_fields`, `case_key`, `examples`, `inherited_rubric_clarification`.

- [new_labels_round1.json](new_labels_round1.json) — Output-review labels; reviewer identity and rules are in the batch method file. Fields include: `9e599e4fa769de71`, `292be69ce1bf4a54`, `7bfd0359fad39319`, `bff0bf498a68a772`, `4b09137a549cbc7e`, `850e2b389d9b12ea`.

- [new_labels_round2.json](new_labels_round2.json) — Output-review labels; reviewer identity and rules are in the batch method file. Fields include: `68983eb3698dd7c9`, `29c314ffd573d142`, `e29d24061161e6de`, `9f4d866becc8f153`, `d40053f9f7b9d703`, `19fe08d6350916c4`.

- [new_labels_round3.json](new_labels_round3.json) — Output-review labels; reviewer identity and rules are in the batch method file. Fields include: `6f83f86ed8328f4b`, `f4136a0c0fa96801`, `8a7986ef447c76c6`.

- [new_labels_round4.json](new_labels_round4.json) — Output-review labels; reviewer identity and rules are in the batch method file. Fields include: `db28de07e2d89787`, `eb0bd6ef400c7623`.

- [new_labels_round5.json](new_labels_round5.json) — Output-review labels; reviewer identity and rules are in the batch method file. Fields include: `90f8d96deee802b1`, `011df97ada6d92b4`.

- [new_labels_round6.json](new_labels_round6.json) — Output-review labels; reviewer identity and rules are in the batch method file. Fields include: `cc572e14f277acca`, `9f3cdd9be95fa756`, `f12564d5b495703e`, `045c74754e35985a`, `3a15d084317ad387`, `83eaf69abe5816fa`.

- [pending_cases.jsonl](pending_cases.jsonl) — Line-delimited records; interpret using the owning batch documentation.

- [private_join.jsonl](private_join.jsonl) — Internal mapping from anonymous review IDs to original cases. Fields include: `record_id`, `case_id`, `source`.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

Read these materials with the owning experiment's plan, sources and report. This README is later-added directory documentation, not a record of rerunning or validating results.

[Return to the parent guide](../README.md)
