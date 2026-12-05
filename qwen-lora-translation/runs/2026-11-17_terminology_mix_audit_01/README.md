English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

# Terminology fine-tuning mixture audit

The corpus audit is complete. Model comparison is planned.

The local corpus has 12,427 annotated English–Chinese pairs. Its visible English text contains 133 matches for `claim` or `claims`. Group-level screening against 29 training-split files and 37 evaluation files, including the exposed Challenge100, leaves two rows. Both are decision descriptions.

- The row that passes the corpus screen uses `claim` in the sense of inheriting an imperial legacy.
- The row with the territorial sense is on hold in the source corpus because the escaped line-break counts differ.

The screened sources yielded zero eligible territorial-sense rows. The shortlist is a local working file and the sense decisions are preliminary assistant judgments. No independent human term review or model comparison has run.

## Proposed comparison

Keep a reviewed core fixed and add equal amounts of reviewed text drawn from the same module or other modules. Use the same starting model, update budget, and evaluation prompts for the two conditions. On newly sourced held-out groups, score whether the translated term is correct, mistranslated, or omitted by module. Set the accepted renderings after contextual review.

## Files

- [Run manifest](run-manifest.json)
- `inputs/` contains the [corpus audit script](inputs/audit_corpus.py) and the local-only `claim-review.local.jsonl` shortlist.
- `outputs/` contains the [corpus counts and source fingerprints](outputs/corpus-audit.json) and the [two sense decisions](outputs/claim-sense-screen.json). Model outputs and scores for this batch belong here.
- `logs/` contains the [corpus audit log](logs/corpus-audit.log). Execution logs for this batch belong here.

[Run index](../README.md)
