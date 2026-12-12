# Why a kettle could count as a potion

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

水壶 (“kettle”) and 药水 (“potion”) share the character 水, “water.” The old rule could count that overlap as a match. We rescored the saved responses and now require the complete candidate to match.

This catches the kettle error but also sends valid synonyms to review. Read the original sentence before deciding whether an unmatched response fits.

### Check row counts

[summary.json](summary.json)

### Original model series

[wordlevel_exp224-7b.literal-v2.jsonl](wordlevel_exp224-7b.literal-v2.jsonl) · [wordlevel_exp224.literal-v2.jsonl](wordlevel_exp224.literal-v2.jsonl)

### Other model families

[wordlevel_xfam-llama32-1b.literal-v2.jsonl](wordlevel_xfam-llama32-1b.literal-v2.jsonl) · [wordlevel_xfam-yi15-9b.literal-v2.jsonl](wordlevel_xfam-yi15-9b.literal-v2.jsonl)
