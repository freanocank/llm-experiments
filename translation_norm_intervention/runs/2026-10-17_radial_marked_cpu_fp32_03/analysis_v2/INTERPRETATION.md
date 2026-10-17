# Interpreting the residual-norm study

English | [中文](INTERPRETATION_ZH.md)

Scaling one source-token residual changes candidate preferences and some decoded words. The two held-out conditions do not establish a consistent improvement in contextual translation. This is an independently reported Qwen2.5-1.5B-Instruct CPU FP32 fallback, not a 7B result.

Sixty synthetic cases in ten lemmas produced1,782design records, including252explicit identity reuses. Selection used36exploratory sentences and was frozen before24new held-out sentences in mouse/palm/date/club. All60clean outputs satisfy the Chinese-short-answer form proxy; that does not certify meaning. Fruit-context date was still rendered as grape in the clean baseline.

L7 alpha0.5 changed8/24decoded outputs; mean total/mean-per-token candidate margin deltas were−0.0530/+0.0856. L3 alpha2 changed7/24, with−2.8937/−2.4449. Absolute mean changes were1.3054/2.9379. Function-word effects were smaller, while readout scaling also produced large changes; the effect depends on position.

Illustrative measured outputs include palm:手掌→手背; fruit-date:葡萄→日期; weapon-club:棒→棍子; and fruit-date:葡萄干→English dates despite an increased candidate margin. Examples are selected after measurement for explanation, not independent human assessment. Accepted-form matches of17→20under shrinking and17→15under enlargement are not accuracy. Synonym coverage, specificity and output language matter; unmatched coconut-tree output in a coconut context cannot automatically be called wrong.

Six L15 scalar traces and one fixed bank case with full selected-position vectors and layerwise KV arrays show approximate immediate scale cancellation by input normalization, followed by directional changes after residual addition and later propagation. KV projections are distinguished from complete residual vectors. Shared-prefix cache/recompute checks pass; decreasing sample counts at later prefix steps prevent a general recovery claim.

The run passed3,055runtime checks and19,609independent design/numerical checks; first-token probability and KL replay errors are below5e−13. No training, weight download or independent human semantic assessment occurred. Four validation lemmas and unequal candidate lengths limit inference; total and mean candidate scores are both reported, neither as calibrated sense probability. Earlier failed or task-inadequate runs remain intact.

See[full statistics and figures](README.md),[all raw output review rows](all-output-review.csv),[measured examples](selected-interpretation-cases.json),and[fixed-case vectors/KV](../../../diagnostics/2026-10-17_marked_mechanism_vectors_01/README.md).
