# How we split the first 2,609 translation pairs

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

On 22 September 2026, we selected 2,609 pairs for the first release (`ek2-real-v0.1`). We kept the project translations unchanged. The [expanded training sets](../../data/prepared/README.md) already include the first 1,006 supervised examples.

| Purpose | Pairs | Independent groups |
|---|---:|---:|
| Supervised fine-tuning (SFT) | 1,006 | 15 |
| GRPO training, shared by runs C, D and F | 1,003 | 25 |
| Validation | 200 | 21 |
| Regular test | 300 | 23 |
| Challenge test | 100 | 40 |

We checked 12,427 candidate pairs against both source archives. Of the 11,864 that passed screening, we selected 2,609 and held 9,255 in reserve. We set aside the other 563 for review. Duplicate entries, competing translations and differences in formatting could all trigger review, even when the translation was accurate. The field `selection_reasons` records why we set each pair aside. We excluded synthetic text and entries rejected during alignment.

## Keeping related passages together

An event title can give away the meaning of a later line. To keep these clues from crossing the boundary between training and testing, we assigned entire groups of related entries to the same split.

1. We matched each pair to its English and Chinese files by path, line number, key and file hash. We inferred each line’s role from its key, path and wording and checked variables, references, icons, markup, line breaks, numbers and unusually large differences in length.
2. We parsed 542 scripts to link events, decisions and storylines through explicit references and shared localization keys. Where we could not identify the event, we kept the whole file together.
3. We merged exact duplicates and templates that differed only in variables or numbers. We also grouped texts whose sets of three-word sequences had a Jaccard similarity of at least 0.75. This rule can miss paraphrases.
4. Using random seed 42, we reserved groups for the regular test, validation and challenge before selecting training groups. Keeping groups intact pushed both training sets slightly above 1,000 pairs.

We aimed for roughly 60% narrative, 25% game mechanics or interface text and 15% lore. The regular test contained 181, 77 and 42 items in those categories. GRPO training contained 572, 332 and 99. These targets and limits on group size shaped the sample. To estimate uncertainty on the regular test, resample its **23 groups**, since lines within an event can be closely related.

For the challenge, at least half the entries in each group had to exhibit two or more of four features in the English source — unusual length, many dynamic expressions, multiple paragraphs or quoted dialogue. Of the 100 entries, 73 qualified individually and 27 accompanied their groups. We chose them before observing any model errors.

## What the model saw

The complete records in `canonical/` let us trace each example to the original archives. The files in `training/` contain the fields used in training.

| Fields | Use |
|---|---|
| English source, module, localization key and English event title when available | Input to supervised fine-tuning |
| Original Chinese translation | Assistant answer during SFT, separate reference for the GRPO reward |
| Evaluation source and reference | Separate files so that the evaluation prompt contains no answer |
| Path, line, hash, text type, complexity, risk flags, selection reasons, token counts and group and split IDs | Selection and analysis |

The `creative_candidate` flag identifies text roles that might call for creative translation. We did not infer emotions, speaker identities or fictional history. A study of speaker or style cues would need documented information shared equally across systems.

## Checks before training

The local tokenizer verified every candidate’s prompt prefix. The longest selected sequence took 662 tokens and the longest supervised answer took 281. Both fit the planned limits of 1,024 and 512 tokens. At this stage we had yet to load the model or verify which tokens the trainer would include in the loss.

All 71 checks on the data, groups and exports passed, as did eight tests of the rules. The audit independently tokenized 15 exported records. These checks cannot tell us who translated each passage, how it was reviewed, whether the historical English matched our snapshot or what the model saw during pretraining. Indirect links between stories may remain. We kept one previously identified case of questionable meaning out of the split.

An earlier draft grouped whole files and namespaces, leaving just two independent groups in the regular test. Before generating translations we switched to script relationships, capped test group sizes and recorded the final IDs and hashes. The drafts remain local. For a later comparison using the same validation set, see [glossary and style guidance (Chinese)](../shared-assets-valid-20260924-presentation/README_ZH.md).

The local corpus directory `data/prepared/ek2-real-v0.1/` contains `README.md`, an 80-row `annotation_preview.csv` and `training/sft/train.jsonl`. The public repository omits the full game text. See [attribution and licensing](../../README.md#corpus-attribution-and-licensing).

- [summary.json](summary.json): Counts, source labels, groups, lengths and hold reasons.
- [audit.json](audit.json): Final automated checks and auditor fingerprint.
- [README_ZH.md](README_ZH.md): Chinese explanation.

[Back to reports](../README.md)
