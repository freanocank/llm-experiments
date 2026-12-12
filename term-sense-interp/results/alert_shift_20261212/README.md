# Do changing margins flag future changes in stable translations?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

[Report in Chinese](研究报告.md) · [Offline case viewer](译词预警实验.html)

The two base models generated 480 new responses each. Of 152 eligible model–item units across 85 sources, just three hit a competing list on both new gaming prompts. The data do not establish reliable error prediction. Human judgments are pending.

## Files

- [Local plan](protocol.md), [examples](packs.txt), [preparation](prepare.py), [inference](generate.py) and [pre-outcome lock](lock.json). Keep the original paired-senses study alongside this one.
- Qwen [features and selection](qwen_features.jsonl), [inputs](qwen_inputs.jsonl), [run](qwen_run01/README.md) and [log](qwen_run01.log).
- Yi [features and selection](yi_features.jsonl), [inputs](yi_inputs.jsonl), [run](yi_run01/README.md) and [log](yi_run01.log).
- [Eligible rows](outcomes.csv), [estimates](estimates.json), [subgroup intervals](supplement.json) and [inventory](run-manifest.json). The CSV records risks −M and −P. The viewer displays the margins M and P.
- [Validation](validate.py), [analysis](analyze.py), [supplement](supplement.py), [independent checks](crosscheck.py), [viewer builder](explorer.py) and [template](viewer.html.in).

## Checks

From this folder, run `python3 -B crosscheck.py` and `python3 -B explorer.py` with the standard library. Use the project environment for `analyze.py` and `supplement.py` with NumPy. The `validate.py` check additionally needs the cached tokenizers. No model inference is required. Use a new batch and fresh run IDs for future work.

[Back to results](../README.md)
