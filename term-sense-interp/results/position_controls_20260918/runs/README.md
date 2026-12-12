# Where did we replace the model’s internal state?

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

We reran 80 earlier prompts for 20 terms to save the vectors needed for this comparison. The 960 interventions tested two positions after blocks 14 and 25.

- **Term position** is the last token of the line that names the word to translate. The model also saw the word inside the English sentence. We left that occurrence untouched.
- **Answer position** is the last token of the prompt, immediately before the model starts the translation.

For each term we tried two other game sentences as sources and averaged the changes in the score gap. Across the 20 terms, replacing a state at block 25 moved the gap by −0.005 at the term position and +1.541 at the answer position. The [full report](../FINAL_REPORT.md) also compares states from different terms. Using the same term as the source had no consistent advantage over using another term.

### Plain text

[qwen7b_base_plain](qwen7b_base_plain/README.md)
