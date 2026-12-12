# What the September rerun fixed

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

The first 14B Instruct run saved 300 responses. A later run supplied the missing 1,353. The early logs leave some settings unknown, so we kept the two groups separate when assessing performance. The combined file below identifies the source of each response.

The [final report](FINAL_REPORT.md) counts 13 full tasks and two scoring checks. The total of 35,680 includes several measurements of the same terms. Choose a table based on the question you want to answer.

| Question | How to read it |
|---|---|
| Which of two translations did the model favor? | In [paired comparisons](analysis/README.md), both candidates are scored over their full length. The mean log probability per token reduces the effect of length. |
| What did the model actually write? | The [exact-match counts](summaries/freegen_literal_v2.json) show how often the first line matched a candidate. Read the remaining answers in context to check for synonyms. |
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
