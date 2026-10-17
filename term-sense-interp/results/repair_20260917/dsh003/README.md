# DSH-003 产物索引：修复 instruct 提取的静默术语位偏移失败

任务书：`review/DSH-TASK-003.md`　执行者：DSH（headless）　日期：2026-09-17

## 一句话

两个 instruct 提取脚本里"找不到 inner token 子序列就 `return 0`"的静默假设偏移已删除，
改为共用纯 Python helper `scripts/_chat_span.py`：完整 inner token 序列必须在 chat
序列里 **有且仅有一处** 匹配，再平移并校验范围；不满足就 fail closed（默认把
`term_start/term_end/margin_term` 标缺失并在行内写 `term_span_status/term_span_reason`，
`--strict-term-span` 时直接报错中止），**任何情况下都不猜偏移 0**。

## 二、本次只动这 4 个文件（无 Git，diff 见 `diff/`）

| 文件 | 状态 | 本轮前 SHA-256 | 本轮后 SHA-256 |
|---|---|---|---|
| `scripts/_chat_span.py` | 新增（共享定位 helper，纯 Python） | — | `1fc69db9…efbf82b` |
| `scripts/02_extract_instruct.py` | 修改 | `7cbf386e…7f554c3` | `cf9df8d8…620a7f7e` |
| `scripts/02_extract_instruct_big.py` | 修改 | `929964ab…fdbd58d5` | `61b8bcd9…b11b1a774` |
| `tests/test_chat_position.py` | 新增（独立测试文件） | — | `d6c9c0fb…2cd0bdcb2` |

未改动：`tests/test_repair.py`、`data/`、`models/`、`results/baseline|patching|analysis`
历史 JSONL、`scripts/23–27`、文档、`review/DSH-TASK-*`、DSH 全局配置。只读文件的
轮次哈希见 `evidence/hashes_round_start.txt`。

> ⚠️ **并发写入说明（必读）**：DSH-002 在本轮进行中也编辑了
> `scripts/02_extract_instruct*.py`（加了 `_lens` 末层自校验：`lens = make_lens_hf(model)`、
> `lens_error` 字段、big 版的 final-norm hook）。因此 `before/` 与 `after/` 之间的
> unified diff **同时包含 DSH-003 的 chat-span 改动和 DSH-002 的 lens 改动**。
> 两者按 hunk 可区分，本目录 `after/` 快照与哈希是"DSH-003 验证时"的确切版本。
> DSH-003 自身没有改 lens 相关代码。

## 三、判据（`scripts/_chat_span.py`）

1. `inner_ids = tok(inner_text, add_special_tokens=False)["input_ids"]`；
2. 在 `chat_ids` 里找 `inner_ids` 的全部连续匹配：**必须恰好 1 处**
   - 0 处 → `no_match`；>1 处 → `multiple_matches`；inner 为空 → `empty_inner`；
3. `span = span0 + offset`，要求 `0 <= start <= end < len(chat_ids)`，否则 `span_out_of_range`；
4. 可选二次校验：平移后的片段解码必须以术语表层形式开头，否则 `expect_mismatch`；
5. 任一不满足：
   - `resolve_chat_span()` → 抛 `ChatSpanError`（strict）；
   - `resolve_chat_span_or_missing()` → 返回 `status != "ok"` 的结果，脚本把
     `term_start/term_end/margin_term` 写 `null`，并把 `term_span_status/term_span_reason`
     写进该行 + 运行结束打印分类计数。
   `span0 is None`（文本里就没定位到术语）→ `term_not_found`，同样标缺失。
   只有 `offset == 0` **被唯一匹配验证**时才可能是 0 偏移。

## 四、可复核命令与退出码

```bash
# 1) 新增测试（19 项：唯一匹配 / 开头合法零偏移 / 无匹配 / 重复匹配 / 越界 + 接线 + 真实 tokenizer）
.venv/bin/python -m unittest discover -s tests -p 'test_chat_position.py' -v
# → Ran 19 tests ... OK    TEST_CHAT_POSITION_EXIT=0       日志 logs/01_new_tests.log

# 2) 既有测试（未改 test_repair.py，确认没被带坏）
.venv/bin/python -m unittest discover -s tests -p 'test_repair.py' -v
# → Ran 20 tests ... OK    TEST_REPAIR_EXIT=0              日志 logs/02_existing_tests.log

# 3) 真实 tokenizer 全量验证（不加载模型权重）
.venv/bin/python results/repair_20260917/dsh003/evidence/verify_0p5b_chat_span.py \
    --json results/repair_20260917/dsh003/evidence/chat_span_verification.json
# → REQUIRED_CHECKS_PASSED=True  VERIFY_EXIT=0             日志 logs/03_verify_tokenizer.log
```

## 五、真实冻结输入验证结果（Qwen2.5-0.5B-Instruct tokenizer，1717 条）

| 检查 | 结果 |
|---|---|
| inner token 序列在 chat 序列中的出现次数 | `{1: 1717}`（全部唯一） |
| `find_term_span` 文本定位 | 1717/1717 命中 |
| `resolve_chat_span` 状态 | `{ok: 1717}`，无失败行 |
| chat 前缀偏移 | 全部 24（Qwen 模板）；与旧 first-match 实现一致 1717/1717 |
| span 范围 / 解码含术语 | 1717/1717 / 1717/1717 |
| 多 sub-token span | 772 条 |

实际 span 两条（详见 `evidence/chat_span_verification.json` 的 `evidence_records`）：

| 记录 | 文本 span | chat span | 解码 |
|---|---|---|---|
| `ace/cond0_noctx` | `[92,92]` → `[578]` | `[116,116]` → `[578]` | `'ace'` |
| `aggro/cond0_noctx` | `[92,93]` → `[15718,299]` | `[116,117]` → `[15718,299]` | `'aggro'` |

负向控制（真实 token 序列上构造）：`no_match` / `multiple_matches` /
`span_out_of_range` 全部按预期 fail closed，strict 模式确实抛 `ChatSpanError`。

旧代码烟测产物 `results/repair_20260917/dsh001/artifacts/dsh001_smoke_15bi.jsonl`
（8 行，旧 `chat_prefix_len` 跑出）：新代码重算的 `term_start/term_end/prompt_len`
**8/8 完全一致**（`evidence/chat_span_verification.json` 的 `prior_artifact`）。

额外 tokenizer 抽查（同项检查，全部 1717/1717）：Qwen2.5-1.5B/7B/14B-Instruct 偏移 24，
Llama-3.2-1B-Instruct 偏移 30；无 `ok` 之外的 status。

## 六、目录内容

```
results/repair_20260917/dsh003/
  README.md                     ← 本文件
  before/                       ← 本轮前副本 + SHA256（02_extract_instruct*.py）
  after/                        ← 验证时的快照 + SHA256（含 DSH-002 并发 lens 改动）
  diff/                         ← unified diff（4 份）+ diff_sha256.txt
  evidence/
    verify_0p5b_chat_span.py    ← 验证脚本（只读 tokenizer，不加载权重）
    chat_span_verification.json ← 全量结果（含每条记录明细，可复算）
    hashes_round_start.txt      ← 只读文件轮次哈希
    hashes_round_end.txt        ← 同上（轮次结束复核）
  logs/                         ← 单测与验证日志（含退出码）
```

重跑证据脚本只需 tokenizer 文件（`models/Qwen2.5-0.5B-Instruct`），不下载、不加载模型、
不写 `results/baseline`。
