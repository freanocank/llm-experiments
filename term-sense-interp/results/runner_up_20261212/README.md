# First-token switches after four identical translations

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

[Chinese report](研究摘要.md) · [Offline case viewer](逐句复核.html) · [Sentence results](outcomes.csv) · [Replication guide](REPLICATION.md)

Qwen2.5-7B translated *code* in *Sandals violate the restaurant’s dress code* as “规定” four times. The runner-up each time was “代码”. When the examples changed, “代码” won twice, once with gaming examples and once with everyday examples.

Can the gap between the two highest scores flag such changes? Two base models translated 96 English nouns in four contexts each. The same sentence appeared with ten sets of examples, giving 7,680 responses across both models. For each model we kept sentences with identical translations and the same unique first-token winner on the four initial prompts. We then ranked those sentences by the mean gap between the two highest logits at the first translation step, smallest first.

| Model | Eligible sentences | Highest-priority quarter | Sentences with a first-token switch under new gaming examples | Found in that quarter |
|---|---:|---:|---:|---:|
| Qwen2.5-7B | 339 | 85 | 14 | 13 |
| Yi-1.5-9B | 315 | 79 | 39 | 28 |

Ranking by the last initial prompt alone found 13 and 26 of the same sets of switching sentences. The study measures output stability. Translation quality was unscored.

## Recompute from saved outputs

Run `python3 -B reproduce.py` in this directory with NumPy installed. It checks [70 file hashes](SHA256SUMS) and recomputes the estimates offline without model weights. The [replication guide](REPLICATION.md) lists the reference versions and explains the optional tokenizer check. The viewer opens directly in a browser.

## Runs

| Model | Initial prompts | Held-out prompts |
|---|---|---|
| Qwen2.5-7B | [Records](qwen_early_run01/README.md) · [Log](qwen_early.log) | [Records](qwen_test_run01/README.md) · [Log](qwen_test.log) |
| Yi-1.5-9B | [Records](yi_early_run01/README.md) · [Log](yi_early.log) | [Records](yi_test_run01/README.md) · [Log](yi_test.log) |

[Full-prompt checks](full_forward/README.md) repeat the first step separately for all 7,680 prompts.

## Design and local locks

[protocol.md](protocol.md) · [design_lock.json](design_lock.json) · [design.py](design.py) · [freeze.py](freeze.py) · [examples.txt](examples.txt) · [games.txt](games.txt) · [tech.txt](tech.txt) · [general.txt](general.txt) · [packs.json](packs.json) · [sources.jsonl](sources.jsonl) · [qwen_inputs.json](qwen_inputs.json) · [yi_inputs.json](yi_inputs.json) · [disjoint.json](disjoint.json) · [inventory.py](inventory.py) · [previous_targets.json](previous_targets.json)

## Generation and scoring

[run.py](run.py) · [forecast.py](forecast.py) · [predictions.jsonl](predictions.jsonl) · [prediction_lock.json](prediction_lock.json)

## Primary results and replay

[estimates.json](estimates.json) · [outcomes.csv](outcomes.csv) · [analyze.py](analyze.py) · [test_analysis.py](test_analysis.py) · [independent.py](independent.py) · [audit.py](audit.py) · [structural_audit.json](structural_audit.json) · [tokenizer_audit.json](tokenizer_audit.json) · [reproduce.py](reproduce.py)

## Additional checks

[influence.py](influence.py) · [influence.json](influence.json) · [exact_destination.py](exact_destination.py) · [exact.json](exact.json) · [exact_sensitivity.py](exact_sensitivity.py) · [exact_sensitivity.json](exact_sensitivity.json) · [fullcheck.py](fullcheck.py) · [portable_check.py](portable_check.py) · [token_cases.py](token_cases.py) · [token_cases.json](token_cases.json) · [examples_audit.py](examples_audit.py)

[Table data and checks](paper/README.md) · [Viewer generator](viewer.py) · [Template](viewer.html.in)

[Back to results](../README.md)
