# Paired senses in English–Chinese term translation

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

**12 December 2026.** Both base models completed inference and automatic diagnostics. The reported outcomes measure string matches and model scores. There are no item-level human judgments.

Each base model has 600 word generations, 40 sentence generations and 480 diagnostic records. Both show an exact-list interaction of +7.5 percentage points, with interval [0.8, 14.2] for Qwen and [0.0, 15.0] for Yi. Five of the nine terms with a positive interaction in each model are shared. In a post hoc check, treating Latin-letter answers as unlisted lowers the Yi interaction to 5.0 points [−3.3, 13.3] and leaves Qwen unchanged. In the ten-term diagnostic, the cue-minus-control interval crosses zero in each model. These are string and score measurements. There is no human accuracy result.

## Files

- [Protocol](protocol.md), [lock](freeze.json), [audit and corrections](audit-note.md), [run manifest](run-manifest.json). The old vocabulary has 224 distinct terms. See the correction to the locked description.
- [Pilot](pilot.py) and [log](pilot.log) replay a historical prompt. [Pairs](pairs.txt), [items](sentences.jsonl), [prompt builder](design.py), [Qwen inputs](qwen_inputs.jsonl) and [Yi inputs](yi_inputs.jsonl) include token IDs, zero-based positions and half-open intervals.
- [Inference](infer.py), [validation](validate.py), [Qwen run](qwen_run01/README.md), [Yi run](yi_run01/README.md), [Qwen log](qwen_run01.log) and [Yi log](yi_run01.log). Preserve these paths. A new run needs a new directory and ID.
- [Analysis](analyze.py), [estimates](estimates.json), [word contrasts](word_contrasts.csv), [interventions](interventions.csv), [exploratory script](sensitivity.py) and [checks](sensitivity.json). Arrays give mean, lower and upper limits. T denotes B or the label as specified. G and O denote the proposed specialist and comparison readings. A question mark denotes an unlisted string.
- [Post hoc scoring checks](publication/referee_checks.json) and [analysis code](publication/referee_checks.py).

## Public verification

Run `python3 -B .project/scripts/check_repo.py` from the repository root. It checks all 32 original inventory entries, model-specific counts and record keys. The archived `crosscheck.py` and `publication/verify.py` require local review or manuscript files. Use a separate copy for analysis scripts that write results.

[Back to results](../README.md)
