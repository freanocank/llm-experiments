# Stable translations under new demonstrations · local pre-outcome plan

12 December 2026. This is a new offline stress test on previously studied items.
The original outputs and descriptive counts were already known. This is not a public preregistration.
No original data, first-paper protocol, or submitted files are changed.

## Target and lock

Given the exact same translation under the four previous prompts A1/B1/A2/B2,
can we rank which items will switch to a listed competing sense on **new**
gaming prompts better than with baseline margins alone? Each new prompt is a separate
greedy query, with no shared conversation or online learning. "Later" means a held-out
prompt variant. No inference about error over calendar time or novel headwords.

Use the same 120 English items, two base checkpoints and frozen lists. Run every item
with two newly constructed gaming sets (G1,G2) and two everyday controls (E1,E2).
Each has eight different examples from the old prompt sets. Match token lengths and
absolute query positions between G and E within each pair and tokenizer, keep query IDs fixed.
Changing all eight examples is a stress test, not an estimate of the effect of swapping just two.
No main item headword or listed Chinese form occurs in those examples. Record token indices
zero-based, ranges half-open. The final prompt position scores the first generated token.
Keep the old word decoder (greedy, newline, EOS or 12 tokens, first line stripped).
Lock code, source checksums, tokenized inputs, scores, eligibility and predictions
before producing new completions. No weight downloads or training.

## Features and population

One unit is one model × source item. A scoreable item must have different first tokens
for the original two canonical candidates. 'hand' is excluded from score analyses.
Require A1=B1=A2=B2 as exact stripped text and membership in the intended list (casefolded).
No exclusions based on new outputs. Keep an exclusion ledger. Additional sensitivity:
require the canonical intended prefix to be the actual first generated token in all four probes.
Use s=+1 for G (specialist intended) and -1 for O. The original margin m is logit
of the specialist first token minus the comparison first token. Let M=mean(s*m_A),
P=mean(s*m_B), D=M-P (positive means erosion toward the competitor). Larger scores mean
higher risk. Compare -M (baseline), -P = D-M (updated margin) and D alone. No fitted
coefficients. A gain of -P over -M need not mean that D has unique explanatory power.

## Outcomes and comparisons

Primary outcome per item is the fraction of the two new gaming queries that hit
the opposite frozen list. Unlisted forms do not count as confirmed opposite hits.
Report separately the unmatched category, any loss of intended-list membership (broad),
and any literal change. These are lexical proxies, not human translation errors.
Do not claim that a fixed list establishes sense or quality.

For each model separately compare all different-noun item pairs within the same
intended sense whose two-pack event fractions differ. A correct ordering scores 1,
a tie 0.5, and a reversal 0. Pool pair credits and denominators across senses.
Primary contrast is concordance(-P) minus concordance(-M). Also report concordance(D),
G/O strata, individual packs, everyday controls, broad loss and prefix-aligned sensitivity.
Resample whole eligible noun clusters 10,000 times with seed 20261212; preserve all
rows and both packs per noun, never compare two copies of a noun to one another.
Give paired percentile intervals and number of undefined resamples. Report leave-one-noun-out
range, total affected items and nouns. With fewer than two affected nouns, report only
descriptive results and mark uncertainty as insufficient. No evidence for consistent
incremental ranking unless both models' lower bounds exceed zero and signs survive
term deletion. No multiple-testing claims from secondary endpoints.
For a practical signal, also report gaming opposite-hit capture in the riskiest ceil(n/4)
per sense (fractional weight for ties at cutoff) and how many flags differ.
Any later change must be identified as exploratory. Human validation would require
independent condition-blind bilingual judgments, including unknown forms, and new items.
