# Base / Instruct Replication and System-Body Crossover

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Fixed batch `system_prompt_crossover_20260919`: 16 main generations and four separate library-prefix checks. Two tasks, two Qwen2.5-7B models, the original eight examples, four exact input constructions, MPS/BF16 greedy decoding, 1024 new-token limit. No article edits or internal-mechanism experiments.

Read the [report](主四组复验与交叉对照_报告.md) first. All eight original A/B outputs matched both historical sets token for token. Instruct produced identical outputs with empty-system and full-system chat inputs on these two tasks. Output compliance and translation suitability are evaluated separately; semantic review is non-independent Agent assessment.

## Direct subdirectories

- [frozen/](frozen/) — Pre-generation plan, exact inputs, historical records, model metadata and hashes, original code and installed-library source snapshots. `models/` contains JSON metadata only, no weights.
- [records/](records/) — Sixteen folders with exact input, P, input IDs, generated IDs, both complete decodes and metadata.
- [implementation_checks/](implementation_checks/) — Four library checks, neutral effective configuration, token comparisons and raw-logit differences.
- [analysis/](analysis/) — Derived repeat evidence, all paired comparisons, counts, conclusions and article-quote offsets.
- [code/](code/) — Preparation, fixed inference, validation and post-run report/package scripts. The inference runner refuses to overwrite this batch.
- [analysis_code_snapshot/](analysis_code_snapshot/) — Post-run analysis/delivery code, frozen separately from the pre-generation runner.
- [logs/](logs/) — Preparation, generation, model runtime configuration, validation and repository-maintenance logs.

## Direct files

- [主四组复验与交叉对照_报告.md](主四组复验与交叉对照_报告.md) — Methods, original four groups, diagnostics, all 16 pairings and claim boundaries.
- [main_results.jsonl](main_results.jsonl) — The complete 16 main records, including inputs, outputs and metadata.
- [完整输入输出.md](完整输入输出.md) — Complete rendered transcripts; TXT and JSONL preserve the exact bytes.
- [正文候选案例.md](正文候选案例.md) — At most two candidate sets; existing articles were not edited.
- [PLAN.md](PLAN.md), [旧实现审查.md](旧实现审查.md) — Fixed protocol and audit of historical implementations.
- [semantic_review.json](semantic_review.json), [pair_review.json](pair_review.json) — Non-independent semantic and paired assessments, retaining uncertainty.
- [input_validation.json](input_validation.json), [validation.json](validation.json) — Input checks and file/protocol consistency, not semantic certification.
- [status.json](status.json), [INFERENCE_RELEASED.json](INFERENCE_RELEASED.json), [run-manifest.json](run-manifest.json) — Completion, resource release and provenance inventory.
- `package_manifest.json`, `PACKAGE_CONTENT_VALIDATION.json`, `DELIVERY_VALIDATION.json` — File identities, credential/weight screening and ZIP readback verification.
- `主四组复验与交叉对照_证据包.zip` and its `.sha256` — Local evidence archive and checksum; ZIPs are excluded from Git and indexed as local artifacts.
- `README.md` / `README_ZH.md` — Bilingual batch guides.

Validation needs the original local tokenizer assets and recorded Python environment. A new inference run must use a new batch directory and authorization; do not overwrite or silently refresh frozen evidence. Missing historical upstream revision for the Instruct local copy remains unknown; this batch records full local weight hashes.

[Parent guide](../README.md)
