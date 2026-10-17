# DSH-003 并发写入记录（不是 DSH-003 的改动）

本轮进行中，另一个 DSH 会话（任务书称 DSH-002 正在改文档与 23–27 脚本）**同时**在写
`scripts/02_extract_instruct*.py`，并顺带更新了 `tests/test_repair.py`、`scripts/25_dsh_compare_extract.py`、
新增 `scripts/28_dsh_verify_claims.py`、`scripts/29_dsh_verify_round.py`。记录如下，供验收时区分归属。

## 1. 两个 instruct 脚本（与 DSH-003 同文件）

| 时间（约） | 事件 | 证据 |
|---|---|---|
| 15:12 | 文件最后写入版本（无 lens 自校验） | `before/*.before_dsh003`，SHA-256 见 `before/before_sha256.txt` |
| **15:22** | **DSH-003 复制 before 副本** | 同上 |
| 15:23–15:24 | DSH-002 加入 `_lens` 末层自校验（`make_lens_hf` / `lens_error` / big 版 final-norm hook），**与 DSH-003 的 chat-span 改动合并进同一文件** | `after/*.after_dsh003` 与 `before/` 的 unified diff：`_lens`、`lens_error`、`output_hidden_states=True`、`_norm_hook` 等 hunk **非 DSH-003 改动** |
| 15:24 | DSH-002 用合并后的脚本跑 0.5B-Instruct 烟测（HF + big，各 8 条），产物含 DSH-003 新字段 | `results/baseline/dsh002_smoke_15bi{,_big}.jsonl`（SHA-256 见 `dsh002_smoke_crosscheck.json`） |
| 15:26+ | DSH-002 继续更新 `tests/test_repair.py`（20 → 26 项测试） | `tests/test_repair.py` SHA-256 由 `a254ecbd…` → `90275c02…` → `9481133e…` |

DSH-003 只改了 chat-span 相关代码（`_chat_span` 接线、`--strict-term-span`、
`term_span_status/term_span_reason/term_span_offset` 字段、探针偏移打印、结束汇总），
没有改 lens / hidden_states / hook 相关任何一行。

## 2. DSH-002 烟测产物对 DSH-003 的旁证（非 DSH-003 自己跑的）

`evidence/dsh002_smoke_crosscheck.json`（只读比对，未改这些文件）：

- 16 行（HF 8 + big 8）`term_span_status` 全部 `ok`、`term_span_offset` 全部 24；
- HF 与 big 的 `term_start/term_end` 逐条一致；
- 与 DSH-001 旧代码产物 `dsh001_smoke_15bi.jsonl` 的 `term_start/term_end/prompt_len`
  逐条一致（8/8）→ 合并后的脚本对已有正常输入没有改偏移，且能真跑通。

> ⚠️ 这是并发会话的产物，DSH-003 不把它算作自己的验证；DSH-003 自己的验证见
> `chat_span_verification.json`（只读 tokenizer、不加载权重）。

## 3. 未触碰声明

DSH-003 没有修改：`tests/test_repair.py`、`scripts/23–27`、`scripts/28–29`、
`notes/`、`review/` 其他文件、`HANDOFF.md`、`README.md`、`data/`、`models/`、
`results/baseline|patching|analysis` 历史 JSONL。
DSH-003 的改动集合 = `diff/` 里的 4 个文件（其中两个 instruct 脚本的 diff 另含
DSH-002 的 lens hunk，已在上表说明）。
