English | [中文](README_ZH.md)

# sentence extension

Completed 60 synthetic cases, 276 design records and 3044 independent numerical/design checks.

![Comparison](comparison.png)

Reused exposed cases, not a new independent holdout. No independent human semantic certification. Output changes, first-token KL and candidate margins are not accuracy. Full-sentence output does not use word-candidate scores at the sentence start. Final-readout restoration controls the first readout, not all KV history.

[All outputs / blank human columns](all-output-review.csv) · [Conditions](condition-summary.csv) · [Per lemma](per-lemma.csv) · [Changed outputs](changed-outputs.json) · [Audit](../independent-audit.json)
