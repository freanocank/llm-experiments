# Why the old exp219 results were excluded

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

The original examples showed how to translate entire sentences. When the task asked for a single term, the model sometimes began with the subject of the sentence instead. In those cases we were scoring the opening of a sentence translation. The intervention also moved from the term line to the position where the answer begins.

The [exclusion note](VOID.md) maps each of the three files below to its replacement in the [baseline records](../baseline/README.md). The revised analysis uses the replacements.

### Reason and replacement list

[VOID.md](VOID.md)

### Excluded answers

[exp219-05b_oldfewshot.jsonl](exp219-05b_oldfewshot.jsonl) · [exp219-7b_oldfewshot.jsonl](exp219-7b_oldfewshot.jsonl) · [exp219_oldfewshot.jsonl](exp219_oldfewshot.jsonl)
