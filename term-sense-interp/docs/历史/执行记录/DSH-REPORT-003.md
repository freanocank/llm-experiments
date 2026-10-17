> 历史材料：状态、数字与旧命令可能过时。当前入口为[实验导读](../../实验导读.md)；本文件保留用于追溯。

# DSH-REPORT-003 · 修复验收发现的静默定位失败

> 任务书：`review/执行记录/DSH-TASK-003.md`　执行者：DSH（headless 会话）　2026-09-17
> 结果一句话：**两个 instruct 提取脚本里"`chat_prefix_len` 找不到 inner token 子序列就
> `return 0`"的静默假设偏移已删除**，改为共用纯 Python helper `scripts/_chat_span.py`
> 做"完整 inner token 序列在 chat 序列中 **有且仅有一处** → 平移 → 范围/术语二次校验"，
> 不满足就 fail closed（默认缺失+原因，`--strict-term-span` 直接报错）。
> 新增 19 项测试全过；用本地 0.5B-Instruct tokenizer 对 **1717/1717** 条真实冻结输入
> 验证：唯一匹配、偏移 24、与旧实现偏移逐条相同、span 解码含术语；旧代码烟测产物
> 8/8 复现。**没有加载任何模型权重、没有改数据/历史结果/其他 DSH 文件。**

---

## 一、完成项对照

| 任务书要求 | 状态 | 证据 |
|---|---|---|
| 两脚本无唯一匹配时不得假设偏移 0，应 fail closed | ✅ | `scripts/_chat_span.py`；旧函数 `chat_prefix_len` 整个删除（测试用 AST 断言其不存在） |
| 共用纯 Python helper：先验完整 inner 序列有且仅有一处，再平移并校验范围 | ✅ | `find_unique_offset` / `shift_span` / `resolve_chat_span` / `resolve_chat_span_or_missing`，不 import torch/transformers |
| 不凭文本字符数算 token 位置 | ✅ | 偏移只在 **token id 序列**上做连续匹配；字符数从不参与 |
| 合成 token 序列覆盖：唯一匹配 / 开头合法零偏移 / 无匹配 / 重复匹配 / span 越界 | ✅ | `tests/test_chat_position.py`（19 项，含额外边界：空序列、术语找不到、二次校验不符、严格模式抛错） |
| 本地 0.5B-Instruct tokenizer 验证 ≥2 条真实冻结输入的 term token span，不加载模型 | ✅ | `evidence/chat_span_verification.json` 的 `evidence_records`（`ace/cond0_noctx`、`aggro/cond0_noctx`），脚本 exit 0 |
| 可复核结果与退出码 | ✅ | `logs/01…03`，退出码逐条记录 |
| 检查修复后对已有正常输入不改变偏移值 | ✅ | 全量 1717/1717 与旧 first-match 偏移一致 + DSH001 旧产物 8/8 span 相同 |
| 保存本轮前副本、unified diff、报告、`results/repair_20260917/dsh003/` | ✅ | `before/`、`after/`、`diff/`、本报告 |

---

## 二、问题与根因

`02_extract_instruct.py` / `02_extract_instruct_big.py` 里的旧实现：

```python
def chat_prefix_len(tok, inner, full_ids):
    inner_ids = tok(inner, add_special_tokens=False)["input_ids"]
    for start in range(len(full_ids) - len(inner_ids) + 1):
        if full_ids[start:start + len(inner_ids)] == inner_ids:
            return start
    return 0        # ← 找不到就当"没有前缀"
```

- `find_term_span` 给的是 **prompt 文本自己的 token 坐标**；喂给模型的是 chat 模板
  渲染后的序列，内容前有前缀（Qwen2.5 实测 24 token，Llama-3.2 实测 30）。
- 一旦 inner 序列匹配不上（换 tokenizer、换模板、内容被特殊 token 切分等），
  偏移静默变 0 → `term_start/term_end/margin_term` 全部错位，且**不报错、不标记**，
  产物看起来完全正常（P33 同类：读数落点错位）。
- 取"第一次匹配"也不安全：序列出现多次时无法判断该用哪一处。

## 三、修复方案

新增 `scripts/_chat_span.py`（纯 Python，只依赖 tokenizer 的 `__call__` / `decode`）：

1. `inner_ids = tok(inner_text, add_special_tokens=False)["input_ids"]`；
2. `find_unique_offset(inner_ids, chat_ids)`：连续匹配必须恰好 1 处，
   0 处 → `ChatSpanError(status="no_match")`，>1 处 → `"multiple_matches"`，
   空序列 → `"empty_inner"`（错误信息带出现次数与位置，明确写"拒绝假设偏移 0"）；
3. `shift_span(span0, offset, len(chat_ids))`：要求 `0 <= start <= end < len(chat_ids)`，
   否则 `"span_out_of_range"`；
4. 可选二次校验 `expect_forms`：平移后的 token 片段解码后必须仍以术语表层形式开头，
   否则 `"expect_mismatch"`（防 span0 来自另一段文本/另一次分词）；
5. `span0 is None` → `"term_not_found"`（文本里本来就没定位到术语）。

两个脚本的接线（两处相同）：

```python
cs = resolver(tok, rec["chat_prompt"], ids, span0,
              expect_forms=surface_forms(rec["term"]))
span = cs.span                       # 只有 cs.ok 才非 None
```

- 默认 `resolve_chat_span_or_missing`：该行写
  `term_start=term_end=margin_term=null`，并写
  `term_span_status`（状态码）、`term_span_reason`（人话原因）、`term_span_offset`；
  运行结束打印分类计数与示例（`⚠️ …未通过唯一验证 N 条：{...}`）。
- `--strict-term-span`：改用 `resolve_chat_span`，第一条不可验证就抛
  `ChatSpanError` 中止（满足"抛明确错误"这一选项）。
- 读数位（`readout_pos`）不变；`margin_term` 只在 `cs.ok` 时计算。
- 探针标定日志新增一行：`术语位偏移（完整序列唯一匹配校验）：status=… offset=… span=…`。

## 四、测试与退出码

```bash
.venv/bin/python -m unittest discover -s tests -p 'test_chat_position.py' -v
# → Ran 19 tests … OK                                  exit 0   logs/01_new_tests.log
.venv/bin/python -m unittest discover -s tests -p 'test_repair.py' -v
# → (DSH-002 更新前 20 项，更新后 26 项)              exit 0   logs/02_existing_tests.log / 02b_…
.venv/bin/python results/repair_20260917/dsh003/evidence/verify_0p5b_chat_span.py \
    --json results/repair_20260917/dsh003/evidence/chat_span_verification.json
# → REQUIRED_CHECKS_PASSED=True                        exit 0   logs/03_verify_tokenizer.log
.venv/bin/python -m py_compile <4 个文件>              exit 0
.venv/bin/python scripts/02_extract_instruct{,_big}.py --help   exit 0（argparse 正常，未加载模型）
```

`tests/test_chat_position.py` 覆盖（全部用合成 id 序列 + 假 tokenizer，不需要 GPU/模型）：

| 类别 | 断言要点 |
|---|---|
| 唯一匹配 | 中间唯一匹配 → offset=2，span 正确平移，`match_count=1` |
| 开头合法零偏移 | chat 序列以 inner 开头 → offset=0 **且必须是唯一匹配验证出来的** |
| 无匹配 | `status=no_match`、span/offset 均 None、原因含"拒绝假设偏移 0"；strict 抛 `ChatSpanError` |
| 重复匹配 | `status=multiple_matches`、`match_count=2`、`matches=(0,3)`；对比旧实现会静默取 0 |
| span 越界 | 平移后越界 → `span_out_of_range`；`shift_span` 负起点/端点到界外都拒绝 |
| 其他边界 | `term_not_found` / `empty_inner` / `expect_mismatch`；严格模式抛错 |
| 脚本接线 | 两脚本 `from _chat_span import`、写 `term_span_status/term_span_reason`、有 `--strict-term-span`；AST 断言 `chat_prefix_len` 函数不存在；helper 代码里没有 `return 0`（AST 检查） |
| 真实 tokenizer | 2 条冻结记录实际 span；抽样 25 条偏移与旧实现相同；DSH001 旧产物 8 行 span 复现 |

> 断言不依赖日志文本：检查的是状态码、span、`ChatSpanError.status` 和 AST，不是"打印了 PASS"。

## 五、真实冻结输入验证（0.5B-Instruct tokenizer，不加载权重）

`evidence/verify_0p5b_chat_span.py`，数据集 `data/processed/dataset.jsonl`
（sha256 `80b3f745…`，全程只读）：

| 检查 | 结果 |
|---|---|
| inner token 序列出现次数 | `{1: 1717}`（全部唯一） |
| `find_term_span` 文本定位 | 1717/1717 |
| `resolve_chat_span` 状态 | `{ok: 1717}` |
| chat 前缀偏移 | 全部 **24**；与旧 first-match 实现逐条相同 **1717/1717** |
| span 在范围内 / 解码含术语 | 1717/1717 / 1717/1717 |
| 多 sub-token span | 772 条 |

实际 span 明细（`evidence_records`）：

| 记录 | 文本坐标 span | chat 坐标 span | 解码 |
|---|---|---|---|
| `ace / cond0_noctx` | `[92,92]` → `[578]` | `[116,116]` → `[578]` | `'ace'` |
| `aggro / cond0_noctx` | `[92,93]` → `[15718,299]` | `[116,117]` → `[15718,299]` | `'aggro'` |

负向控制（在**真实 token 序列**上构造，不是纯合成）：把 inner 首 token 改掉 → `no_match`；
inner 序列拼两次 → `multiple_matches`；用真实 span0/offset 但把 chat 长度截短 →
`span_out_of_range`；strict 模式确实抛 `ChatSpanError`。

**旧产物复现**：`results/repair_20260917/dsh001/artifacts/dsh001_smoke_15bi.jsonl`
（8 行，用旧 `chat_prefix_len` 跑出）→ 新代码重算 `term_start/term_end/prompt_len`
**8/8 完全一致**。即"对已有正常输入不改偏移值"。

**额外 tokenizer 抽查**（同项检查，全部 1717/1717 ok、旧偏移逐条一致、0 失败）：
Qwen2.5-1.5B-Instruct 偏移 24、Qwen2.5-7B-Instruct 24、Qwen2.5-14B-Instruct 24、
Llama-3.2-1B-Instruct 30。

## 六、独立文件边界与并发写入（重要）

本轮只改 4 个文件：

| 文件 | 前 SHA-256 | 后 SHA-256 |
|---|---|---|
| `scripts/_chat_span.py`（新） | — | `1fc69db95133fc2c9f530513738b44b5c6d9b7b279e091fd8a99d5cf5efbf82b` |
| `scripts/02_extract_instruct.py` | `7cbf386e…7f554c3` | `cf9df8d8f0b94d56e491a03351ee43f8aea020e020f6dfc2b1089c11620a7f7e` |
| `scripts/02_extract_instruct_big.py` | `929964ab…fdbd58d5` | `61b8bcd943b3b3f1c97734b9859b1c5a36c9a535094220d92d09c33b11b1a774` |
| `tests/test_chat_position.py`（新） | — | `d6c9c0fbc5c4c5da290e71855204eeeb82a680ff28afb7d06ccd1932cd0bdcb2` |

⚠️ **DSH-002 在本轮进行中也编辑了 `02_extract_instruct*.py`**（加入 `_lens` 末层自校验、
`lens_error` 字段、big 版 final-norm hook），发生在 DSH-003 的 before 副本（15:22）之后。
因此 `before/ → after/` 的 unified diff **同时包含两方的 hunk**：chat-span 相关是 DSH-003，
`_lens`/`lens_error`/`output_hidden_states`/hook 相关是 DSH-002。`after/` 快照与哈希
是 DSH-003 验证时的确切版本；详细时间线与归属见 `evidence/concurrent_writes_note.md`。

DSH-003 **没有**修改 `tests/test_repair.py`、`scripts/23–29`、文档、`data/`、`models/`、
`results/baseline|patching|analysis` 历史 JSONL。`tests/test_repair.py` 在会话中被
DSH-002 更新了两次（`a254ecbd…` → `90275c02…` → `9481133e…`）；DSH-003 在更新前后
各跑了一次，更新后 26/26 通过（`logs/02b_…`）。

旁证（非 DSH-003 跑的）：DSH-002 用**合并后的**脚本在 15:24 跑了 0.5B-Instruct 烟测
（HF + big 各 8 条），16 行 `term_span_status` 全 `ok`、`term_span_offset` 全 24，
span 与 DSH-001 旧产物逐条相同 → 合并版本能端到端跑通。见
`evidence/dsh002_smoke_crosscheck.json`。

## 七、诚实的限制

1. **不追溯修复历史产物**：本修复只保证"以后不再写错偏移"。`results/baseline` 里已有的
   instruct 产物仍是旧代码写的（没有 `term_span_status` 字段）。对本次测过的 4 个
   instruct tokenizer × 1717 条，旧偏移与新验证结果逐条相同，所以这些历史偏移是可信的；
   但这只对**被测过的 tokenizer/模板/冻结输入**成立，不能外推到未测模型。
2. **没有加载模型权重重跑提取**（任务书明确"不必再次加载模型"）；端到端跑通由 DSH-002 的
   并发烟测旁证，不是 DSH-003 自己跑的。
3. `--strict-term-span` 与默认模式的取舍：默认模式会继续跑完并把问题行标缺失，
   适合长跑；若希望"一有问题就停"，用 `--strict-term-span`。两种都不写猜测偏移。
4. 二次校验（`expect_forms`）用的是 `_terms_util.surface_forms`，只检查"解码以某个表层形式
   开头"，不能证明语义正确（术语本身是否该读这个位置仍由 `find_term_span` 决定，
   那是另一个既有问题，不在本任务范围）。
5. 本轮**没有**跑 14B、没有下载、没有改 DSH 配置、没有创建 goal。

## 八、证据路径索引

```
results/repair_20260917/dsh003/
  README.md                     产物索引 + 判据 + 复跑命令
  before/                       本轮前副本 + before_sha256.txt
  after/                        验证时快照 + after_sha256.txt
  diff/                         4 份 unified diff + diff_sha256.txt
  evidence/
    verify_0p5b_chat_span.py    验证脚本（只读 tokenizer，不加载权重）
    chat_span_verification.json 1717 条全量结果（含逐条明细，可复算）
    dsh002_smoke_crosscheck.json DSH-002 并发烟测与旧产物的只读比对
    concurrent_writes_note.md   并发写入时间线与归属
    hashes_round_start.txt / hashes_round_end.txt
  logs/
    01_new_tests.log            19 项，exit 0
    02_existing_tests.log       test_repair 20 项，exit 0（DSH-002 更新前）
    02b_existing_tests_after_dsh002_edit.log  test_repair 26 项，exit 0（更新后）
    03_verify_tokenizer.log     REQUIRED_CHECKS_PASSED=True，exit 0
```

## 九、下一轮建议

1. 若要引用 instruct 的 `margin_term`，用新 tag 重跑一次（新脚本会写
   `term_span_status/term_span_reason/term_span_offset`，可逐行审计）；
   旧的 1.5B/14B instruct 产物没有这些字段，无法事后区分"验证过"与"未验证"。
2. 把 `_chat_span` 的同一判据用到其他"文本坐标 → 模型序列坐标"的地方
   （例如将来任何 `apply_chat_template` 的探针脚本），并删掉各自的偏移实现。
3. 若要让"缺失行"在批量产物里更显眼，可在 `_run_guard.finish_run` 或审计脚本里把
   `term_span_status != ok` 的计数纳入完成判据（本轮未改公共模块，避免影响其他 DSH）。
