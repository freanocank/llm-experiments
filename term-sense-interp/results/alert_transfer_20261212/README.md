# Forecast evaluation on 60 new target words

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

[Chinese report](研究报告.md) · [Offline viewer](新词验证看板.html) · [Eligible outcomes](outcomes.csv) · [Integrity checks](recheck.json)

The two models produced 3,840 responses across 240 sentences and 60 new words. For the 370 eligible model–sentence pairs, only one of 740 held-out gaming outputs matched the competing list. There is too little evidence to establish reliable error prediction.

## Study files

[Input checks](input_audit.py) and [evidence](input_audit.json) cover item and example reuse, cue overlap, prompt positions and token counts.

- [Plan](protocol.md), [design lock](design_lock.json), [RPG](rpg.txt), [sports and games](play.txt), [UI and hardware](ui.txt), [examples](example_pool.txt), [selected packs](packs.json), [materials](materials.py), [freezing](freeze.py), [sources](sentences.jsonl), [Qwen inputs](qwen_inputs.jsonl), [Yi inputs](yi_inputs.jsonl).
- [Generator](run.py), [forecast logic](forecast.py), [historical coefficients](coefficients.json), [selection and forecasts](predictions.jsonl), [prediction lock](prediction_lock.json).
- [Supplement](supplement_plan.md), [auxiliary fits](sensitivity_weights.json), [first analysis lock](analysis_lock.json), [pre-test field correction](analysis_revision.md), [second analysis lock](analysis_v2_lock.json). Keep analysis.py and robustness.py for audit only. Use [analysis_v2.py](analysis_v2.py) for [estimates](estimates.json) and [robustness_v2.py](robustness_v2.py) for [sensitivity](sensitivity.json). CSV old is the early translation, oldrisk its baseline probability. A and B are negative mean margins. D equals B minus A.
- [Viewer generator](viewer.py) and [template](viewer.html.in).

## Additional exploration

[Alternatives](exploration.md) · [Timing](exploration_lock.json) · [Code](alternatives.py) · [Results](alternatives.json). Proposed after observing Qwen results, during Yi test generation.

## Runs

| Model | Early | Held-out |
|---|---|---|
| Qwen2.5-7B | [Records](qwen_early_run01/README.md) · [Log](qwen_early.log) | [Records](qwen_test_run01/README.md) · [Log](qwen_test.log) |
| Yi-1.5-9B | [Records](yi_early_run01/README.md) · [Log](yi_early.log) | [Records](yi_test_run01/README.md) · [Log](yi_test.log) |

## Reproduction

Use the standard library to run [recheck.py](recheck.py), which calls [crosscheck.py](crosscheck.py), and [viewer.py](viewer.py). Use the original environment for [unit tests](test_analysis.py), [validation](validate.py) with local tokenizers, the two V2 analyses and [receipt verification](receipt.py). See [checks](checks.json) and [manifest](run-manifest.json). Keep original relative paths. Future experiments require a new directory.

[Back to results](../README.md)
