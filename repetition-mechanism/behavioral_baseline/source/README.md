# source — Source snapshots of earlier controls and manuscript

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Source snapshots of earlier controls and manuscript.

The standalone example-count article was cancelled on 2026-10-17. Its six former article-directory files are archived here with their original bytes; this directory is a historical source archive.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Files in this directory

- [Base与Instruct_示例数量补测修订稿.md](Base与Instruct_示例数量补测修订稿.md) / [HTML](Base与Instruct_示例数量补测修订稿.html) — Archived draft for the cancelled standalone article.

- [实验补充_24份完整输入与输出.md](实验补充_24份完整输入与输出.md) / [HTML](实验补充_24份完整输入与输出.html) — Archived full-input/output appendix.

- [示例数量旧稿目录说明_EN.md](示例数量旧稿目录说明_EN.md) / [中文](示例数量旧稿目录说明_ZH.md) — Original article-directory guides, retained as historical snapshots.

- [REPORT.md](REPORT.md) — Report for the owning batch; scope and limitations are stated in its text.

- [manifest.json](manifest.json) — Identity/provenance manifest for the run, sources or delivery. Fields include: `source_article`, `sha256`, `scope`, `snapshots_sha256`.

- [short_comparison.jsonl](short_comparison.jsonl) — Generated text, token IDs and stop records for the earlier short-window comparison. Fields include: `variant`, `record_id`, `term`, `generated_token_ids`, `gen`, `stop_reason`.

- [summary.json](summary.json) — Summary derived from existing records. Fields include: `status`, `design`, `common_eos_token_ids`, `short_max_new_tokens`, `long_max_new_tokens`, `short_total`.

- [原公众号案例展开稿.md](%E5%8E%9F%E5%85%AC%E4%BC%97%E5%8F%B7%E6%A1%88%E4%BE%8B%E5%B1%95%E5%BC%80%E7%A8%BF.md) — Source snapshot of the article draft before the ablation supplement.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

These files retain data or process records from their own runs. Check filenames together with model, condition and batch identity. Preserve raw inputs/outputs and create a separate directory for a new run.

[Return to the parent guide](../README.md)
