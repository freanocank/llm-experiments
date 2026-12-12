# How were the first 2,609 items assigned?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

22 September 2026. Rules screened the texts and kept related story items together. The table shows `ek2-real-v0.1`, with the project translations unchanged. The [expanded SFT set](../../data/prepared/README.md) includes these 1,006 supervised examples.

| Split | Rows | Independent groups |
|---|---:|---:|
| SFT train | 1,006 | 15 |
| GRPO train shared by C/D/F | 1,003 | 25 |
| Validation | 200 | 21 |
| Routine test | 300 | 23 |
| Additional challenge | 100 | 40 |

All 12,427 original bilingual candidates were checked against both source archives. Of these, 11,864 passed the current rules, 563 were held and 2,609 selected; 9,255 eligible rows remain in reserve. Holds include duplication, multiple target variants and conservative formatting flags; they are not all proven mistranslations. Earlier alignment quarantine and synthetic data remain excluded.

## Processing and field use

The pipeline checks archive provenance; derives text-role and source-structure labels from keys, paths and strings; flags bracket/reference/icon/markup/newline/number and extreme-length differences; parses 542 event, decision and story scripts; groups declared/referenced events, shared localization owners, duplicates and masked templates; and exports complete eligible groups using seed 42. Unresolved owners fall back to whole files. Near-duplicate grouping uses exact word-trigram Jaccard >= 0.75, not semantic similarity.

Routine test, validation and challenge groups are reserved before training groups. Module targets are approximately 60% narrative, 25% mechanics/UI and 15% lore; groups are never split to force ratios. Actual routine test counts are 181/77/42 and GRPO counts 572/332/99. Group-size restrictions make this a scoped pilot sample, not a natural random sample of all project text. Test uncertainty must account for only 23 independent groups.

Challenge selection uses source structure: at least half of each eligible group must have two or more of long source, many dynamic expressions, multiple paragraphs and quoted speech. The export contains 73 high-complexity rows and 27 group companions. No baseline failures were used; complexity is not observed model difficulty.

The canonical JSONL retains original source/reference, key/path/line/hash, text type, source features, structure complexity, risk flags, selection reasons, token lengths and split/group identities. The SFT exporter consumes only source, module, source-side context and original target. Context contains the localization key and an available English event title. SFT messages hold the target as the assistant answer; GRPO exports keep the reward reference separate from the prompt. Evaluation inputs and references are separate files. Risk flags, group/split IDs and length measurements are not model instructions.

JSON fields do not enter training automatically. Rich author/style/background fields can support conditional generation or analysis when the training serializer uses them. This study currently learns project translation from reliable bilingual pairs; it does not invent speaker identities, emotions or lore. `creative_candidate` is only a role-based candidate flag, not a semantic creativity judgment. Future speaker/style conditions should use real evidence and equal information for all compared systems.

All candidate message prefixes were checked using the local tokenizer. Selected complete sequences reach 662 tokens and supervised suffixes 281, within the proposed 1,024 sequence and 512 completion limits without truncation. Actual trainer masking and model loading remain unverified.

## Evidence and limits

The final audit passes 71 integrity/group/export checks, with 8 rule tests passing. It independently retokenizes 15 exported records. These are engineering checks, not semantic certification, proof of all possible leakage or evidence of model improvement. Unknowns include historical source-version equality, platform review stages, row authorship, pretraining exposure and indirect script/semantic paraphrase links. One previously identified semantic concern remains held; project translations are preserved verbatim.

An earlier development grouping by whole files/namespaces left only two test groups. It was replaced with script relationship grouping and test group-size caps before any model generation. Draft packages remain local; the final IDs and hashes are separately frozen. See the later [validation comparison with shared guidance (Chinese)](../shared-assets-valid-20260924-presentation/README_ZH.md).

Local paths from the experiment directory: `data/prepared/ek2-real-v0.1/README.md`, `data/prepared/ek2-real-v0.1/annotation_preview.csv` (80 rows), and `data/prepared/ek2-real-v0.1/training/sft/train.jsonl`. Corpus text remains ignored by Git. Attribution and licensing follow the [experiment notice](../../README.md#corpus-attribution-and-licensing).

- [summary.json](summary.json): Counts, source labels, groups, lengths and hold reasons.
- [audit.json](audit.json): Final automated checks and auditor fingerprint.
- [README_ZH.md](README_ZH.md): Chinese explanation.

[Back to reports](../README.md)
