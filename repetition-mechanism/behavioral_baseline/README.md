# Base / Instruct Input Conditions and Output Behavior

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Two separately preserved batches compare craft/support behavior in Qwen2.5-7B Base and Instruct: the earlier 24-record 0/1/8-example ablation and the 16-record system-body/message-structure crossover, with four additional implementation checks. Start with docs/ for the current evidence overview. These counts are not independent task counts.

The standalone 0/1/8-example article was cancelled on 2026-10-17. Its manuscripts and full-output appendix are archived in source/; the separate article/ directory has been removed. The experiment remains supplementary evidence.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Subdirectories

- [docs/](docs/README.md) — Current cross-batch overview and citation boundaries.

- [analysis/](analysis/README.md) — Behavioral metrics, article excerpts and checks for the example-count ablation.

- [evidence_package_20260919/](evidence_package_20260919/README.md) — Complete curated evidence package and article supplement.

- [experiment/](experiment/README.md) — Original ablation run, frozen inputs and validation.

- [figures/](figures/README.md) — Generation-length charts and training-stage illustration for the behavioral study.

- [scripts/](scripts/README.md) — Run, analysis and document-building utilities.

- [source/](source/README.md) — Earlier controls, source snapshots and archived manuscripts for the cancelled article.

- [system_prompt_crossover_20260919/](system_prompt_crossover_20260919/README.md) — Fixed four-group replication and system-body crossover: 16 main generations with complete evidence and separate implementation checks.

## Files in this directory

- [DELIVERY_MANIFEST.json](DELIVERY_MANIFEST.json) — Snapshot of file identities at delivery. Fields include: `status`, `scope`, `generated_records`, `old_control_token_matches`, `plotted_data_rows_verified`, `appendix_html_transcripts_exact`.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

system_prompt_crossover_20260919/ preserves the completed 16-record replication and crossover. All eight original A/B outputs matched both historical sets; four library-prefix checks passed. Instruct produced identical outputs with empty-system and full-system chat inputs on these two tasks, but concise output did not guarantee suitable translation. Semantic assessments are non-independent Agent reviews.

experiment/ and evidence_package_20260919/ preserve the earlier 24-record example-count batch; source/ holds its historical controls and archived manuscripts. analysis/, figures/ and scripts/ retain that earlier scope. New results do not retroactively change these files or expand the number of independent tasks. These are behavioral comparisons, not internal-mechanism proofs.

[Return to the parent guide](../README.md)
