# documentation_20260917 — 教学演示的真实输出及文档迁移检查

[English](README.md) | 中文

<!-- directory-readme: v1 -->

教学演示的真实输出及文档迁移检查。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 本目录文件

- [ace_full_prompt.txt](ace_full_prompt.txt) — 文本说明、模板或运行材料。

- `before_documents.zip` — 已打包的归档附件；本地保留。

- [build_guide.py](build_guide.py) — 脚本；作者说明：生成当前唯一实验导读；以真实输入、教学观测与冻结研究结果为来源。。

- [final_validation.json](final_validation.json) — 已保存的检查项与结果；不是新的验证执行。字段包括：`verified_at`, `moved_files`, `entry_snapshots`, `original_document_archive_verified`, `protected_existing_files_unchanged`, `learning_programs`。

- [hidden_state_demo.json](hidden_state_demo.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`kind`, `captured_at`, `term`, `condition`, `prompt`, `prompt_token_count`。

- [hidden_state_demo.stderr.txt](hidden_state_demo.stderr.txt) — 已保存的错误／诊断输出。

- [hidden_state_demo.stdout.txt](hidden_state_demo.stdout.txt) — 已保存的标准输出。

- [migration.json](migration.json) — 搬迁前后路径、文件数量与字节一致性记录。字段包括：`executed_at`, `records`, `link_updated_files`, `protected_file_count`, `protected_files_unchanged`, `original_bytes_archive`。

- [organize.py](organize.py) — 脚本；作者说明：本次文档重组的执行记录。不是日常运行入口；禁止重复执行。。

- [protected_before.json](protected_before.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`scripts/demo_layers.py`, `scripts/terms_clean.py`, `scripts/terms.py`, `scripts/archive_04_patch_v1.py`, `scripts/22_freegen_summary.py`, `scripts/_run_guard.py`。

- [token_scores_20260918.json](token_scores_20260918.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`kind`, `captured_at`, `source_record`, `source_record_sha256`, `term`, `condition`。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

本目录材料需要结合所属实验的计划、来源与报告阅读。此 README 是后补的目录说明，不是重新运行或验证结果的记录。

[返回上一级说明](../README_ZH.md)
