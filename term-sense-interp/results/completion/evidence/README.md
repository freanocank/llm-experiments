# Did the rerun preserve the inputs and scoring rule?

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

Use `final_source_index.json` to trace an output back to its run. The hash checks identify the input versions. The boundary and scoring checks show how the program split and scored the proposed translations.

For the 14B Instruct results, `freegen_coverage.json` distinguishes the 300 earlier responses from the 1,353 added later. The counts tell you which inputs have an answer. To assess the translations, review those answers in context.

### Source index and verification

[final_acceptance.json](final_acceptance.json) · [final_source_index.json](final_source_index.json) · [independent_verification.json](independent_verification.json)

### Version identity and coverage

[freegen_coverage.json](freegen_coverage.json) · [frozen_input_hash_check.json](frozen_input_hash_check.json) · [historical_hash_check.json](historical_hash_check.json) · [historical_hashes.json](historical_hashes.json)

### Boundaries and scoring equivalence

[candidate_boundary_preflight.json](candidate_boundary_preflight.json) · [candidate_score_equivalence.json](candidate_score_equivalence.json)

### Selected output scores

[score-05b-v1-selected-logits.json](score-05b-v1-selected-logits.json) · [score-14b-v1-selected-logits.json](score-14b-v1-selected-logits.json) · [score-15b-v1-selected-logits.json](score-15b-v1-selected-logits.json) · [score-7b-v1-selected-logits.json](score-7b-v1-selected-logits.json) · [score-smoke-candidate-selected-logits.json](score-smoke-candidate-selected-logits.json)

### Last progress record

[heartbeat_latest.json](heartbeat_latest.json)
