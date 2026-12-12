# Where in the prompt did we read the score?

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

Take the [full ace prompt](ace_full_prompt.txt) and compare the [saved output](hidden_state_demo.stdout.txt). The 0.5B tokenizer split this input into 178 tokens, numbered from zero. The term on its own line is at 171. Position 177 is the colon at the end of the prompt. The scores there predict what starts the answer.

After each of the 24 blocks, each position has 896 numbers. The demo prints the first six from selected blocks. The highest-scoring next token was 射. A single token cannot tell us how the whole translation ended. This example uses a smaller model than the 7B and 14B comparisons.

### Input, state and output scores

[ace_full_prompt.txt](ace_full_prompt.txt) · [hidden_state_demo.json](hidden_state_demo.json) · [hidden_state_demo.stderr.txt](hidden_state_demo.stderr.txt) · [hidden_state_demo.stdout.txt](hidden_state_demo.stdout.txt) · [token_scores_20260918.json](token_scores_20260918.json)

### How the walkthrough was prepared

[build_guide.py](build_guide.py) · [final_validation.json](final_validation.json) · [migration.json](migration.json) · [organize.py](organize.py) · [protected_before.json](protected_before.json)
