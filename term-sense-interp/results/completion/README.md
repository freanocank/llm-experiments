# What the September rerun fixed

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

A 14B Instruct run had saved 300 answers but lacked enough information to verify how they were produced. The team generated the missing 1,353 answers separately. The combined file below records where each row came from. Keep the groups separate if estimating performance.

The [final report](FINAL_REPORT.md) counts 13 full tasks and two scoring checks. Its 35,680 units cover different measurements of the same terms. To interpret a number, identify which of the following questions it addresses.

| Question | How to read it |
|---|---|
| Which candidate fits the context better? | In [paired comparisons](analysis/README.md), both candidates are scored over their full length. The mean log probability per token reduces the effect of length. |
| What did the model actually write? | The [literal labels](summaries/freegen_literal_v2.json) count first-line matches. Other translations need review. |
| What changed after replacing the internal state? | [The ace example](interpretability/README.md) shows how a full recovery of a score can leave the everyday candidate ahead. |

### Reports, design and progress

[FINAL_REPORT.md](FINAL_REPORT.md) · [REPORT.md](REPORT.md) · [frozen](frozen) · [plan.json](plan.json) · [status.json](status.json)

### Summaries, reanalysis and checks

[analysis](analysis/README.md) · [evidence](evidence/README.md) · [interpretability](interpretability/README.md) · [saved_wordlevel_rejudged](saved_wordlevel_rejudged/README.md) · [summaries](summaries/README.md)

### 14B Instruct answers with source labels

[freegen_14bi_combined_view.literal-v2.jsonl](freegen_14bi_combined_view.literal-v2.jsonl)

### Candidate scores by model and checks on small inputs

[score-05b-v1.jsonl](score-05b-v1.jsonl) · [score-05b-v1.run.json](score-05b-v1.run.json) · [score-14b-v1.jsonl](score-14b-v1.jsonl) · [score-14b-v1.run.json](score-14b-v1.run.json) · [score-15b-v1.jsonl](score-15b-v1.jsonl) · [score-15b-v1.run.json](score-15b-v1.run.json) · [score-7b-v1.jsonl](score-7b-v1.jsonl) · [score-7b-v1.run.json](score-7b-v1.run.json) · [score-smoke-candidate.jsonl](score-smoke-candidate.jsonl) · [score-smoke-candidate.run.json](score-smoke-candidate.run.json) · [wordlevel_completion-score-smoke-reference.jsonl](wordlevel_completion-score-smoke-reference.jsonl) · [wordlevel_completion-score-smoke-reference.run.json](wordlevel_completion-score-smoke-reference.run.json)

### How the records were produced and checked

[code](code/README.md) · [finalize.py](finalize.py) · [logs](logs/README.md) · [rejudge_saved_wordlevel.py](rejudge_saved_wordlevel.py) · [verify_results.py](verify_results.py)
