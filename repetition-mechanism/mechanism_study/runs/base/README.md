# Base records and the seven skipped measurements

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Look for `skip` in `observations.jsonl`. Seven first lines ended inside a token, so the file contains 29 usable measurements and seven explanations. Predictions after a fixed translation are available for every prompt.

The three short loops came from plain-text *craft* with zero or one example and *support* with eight. In the two history files, `shots` counts examples in the prompt and `copies` counts repetitions of the loop. To compare the inputs and results for one loop, start with `qwen7b_base_plain__support__shots8`.

- **Predictions and skipped positions**  [observations.jsonl](observations.jsonl)
- **Loop inputs and measurements**  [loop_inputs.jsonl](loop_inputs.jsonl) · [loop_history.jsonl](loop_history.jsonl)
- **Run settings and vector inventory**  [run_manifest.json](run_manifest.json) · [status.json](status.json) · [vector_manifest.json](vector_manifest.json)

[Run records](../README.md)
