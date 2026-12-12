# Where in the prompt did we read the score?

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

Compare the [full *ace* prompt](ace_full_prompt.txt) with the [saved output](hidden_state_demo.stdout.txt). The 0.5B tokenizer split the input into 178 tokens, numbered from zero. Position 171 is the word on its own line. Position 177 is the colon at the end of the prompt. Scores at the colon predict the first token of the translation.

Each of the 24 blocks computes 896 numbers per position. The demo prints the first six numbers from the final position at selected layers. It stops after scoring the next token. The winner was 射, which can begin a word for shooting. The larger 7B and 14B experiments used different models.

### Input, state and output scores

[ace_full_prompt.txt](ace_full_prompt.txt) · [hidden_state_demo.json](hidden_state_demo.json) · [hidden_state_demo.stderr.txt](hidden_state_demo.stderr.txt) · [hidden_state_demo.stdout.txt](hidden_state_demo.stdout.txt) · [token_scores_20260918.json](token_scores_20260918.json)

### How the walkthrough was prepared

[build_guide.py](build_guide.py) · [final_validation.json](final_validation.json) · [migration.json](migration.json) · [organize.py](organize.py) · [protected_before.json](protected_before.json)
