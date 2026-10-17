> 历史材料：状态、数字与旧命令可能过时。当前入口为[实验导读](../../实验导读.md)；本文件保留用于追溯。

# DSH-REPORT-004 · 最终教学文档收敛与验收打包

> 任务书：`review/执行记录/DSH-TASK-004.md`　执行者：DSH（headless 会话）　2026-09-17
> 结果一句话：**短版指南已替换并归档旧版；HANDOFF 的 1653 分解已改为 216×7+141
> （旧分解标历史错误）；27 个轮次起始文件哈希 27/27 未变；47 个更早快照文件中仅
> `freegen-15bi` 因时间快照差异不同（现 1653 条）；单测 45 项、003 定位测试 19 项、
> 002 失败路径 26 项、两道只读门禁全部 exit 0。未加载任何模型权重、未改数据。**
>
> ⚠️ 本报告的"通过"只表示**测量工具自洽与文档一致**，不表示任何语义结论被验证。

---

## 一、完成项对照

| 任务书条目 | 状态 | 证据 |
|---|---|---|
| 用短版正文替换 `notes/16`，旧版归档 `review/history` | ✅ | 旧版 SHA-256 `bb33586d…` 468 行 → `review/history/notes16-修复与学习指南-20260917-1529.md`（哈希相同）；新短版只允许补充已核对数字与链接（§二） |
| `DSH-REPORT-001` 顶部加"首轮未通过验收"提示，不指向它作当前权威 | ✅ | 顶部 🛑 区块 + `1653` 分解与 `lens_error` 两处历史错误就地标注（§三） |
| 纠正 HANDOFF 的 1653 分解为 216×7+141，旧分解标历史错误 | ✅ | `HANDOFF.md` §一.3；只读重算 `results/repair_20260917/dsh004/evidence/final_readonly_check.json` §C（§三） |
| 验收 27 个轮次起始原始文件哈希未变 | ✅ | `scripts/31_dsh_verify_final.py` A 段 27/27 unchanged，exit 0；`scripts/29_dsh_verify_round.py` 复跑同样 27/27（§四） |
| 47 个更早 `before.json` 原始文件如实写明时间快照差异 | ✅ | 只读重算 47 条：仅 `freegen-15bi` 不同（现 1653 条）；不宣称全部 47 未变、不归因改动者（§四） |
| 最终单测 + 只读证据校验（002 失败退出、003 定位测试） | ✅ | 命令/退出码/日志见 §五 |
| 核对报告限制，不把 instruct 无 lens 的字段说成已验证 lens | ✅ | `review/执行记录/DSH-REPORT-001.md` §七.5 已就地更正；限制清单见 §六 |
| 输出 `review/执行记录/DSH-REPORT-004.md`、最终摘要并复制到用户 outputs 目录 | ✅ | 本报告 + `outputs/repair/DSH-摘要-004.md`；外目录复制状态见 §七 |
| 不新增理论、不启动模型、不改数据、不更新全局配置 | ✅ | 全程只读 `data/` 与历史产物；唯一"模型"调用是 003 的 tokenizer-only 校验（不加载权重） |

---

## 二、notes/16 替换与归档

| 项 | 值 |
|---|---|
| 旧版（被替换） | `notes/16-修复与学习指南.md`，468 行，SHA-256 `bb33586de64fe7bfea045a47ea469ca14f8e1c6361177904d4d2a666d2cb86d6` |
| 旧版归档 | `review/history/notes16-修复与学习指南-20260917-1529.md`（SHA-256 与旧版逐字节相同） |
| 新版 | `notes/16-修复与学习指南.md`，短版正文（任务书 §"短版正文开始/结束"原文），仅追加"数字与证据出处"链接与 004 报告链接 |

短版正文未扩写旧版错误、未新增例子。相对任务书原文，只做了两类补充：

1. **已核对数字的精确值**（正文原有约数不变）：650/249/690/64、效应量 3.7818、
   比值 0.6707（旧 1.8909 / 1.3414）、末层误差 1.717e-05 / 2.003e-05；
2. **文件链接**：`claim_recheck.json`、`chat_span_verification.json`、14B 缺失冻结输入
   `.meta.json`、`review30_blind.json`、27 文件哈希存证与 `scripts/29`。

旧长版仍有一处历史副本（不丢历史）：`results/repair_20260917/dsh002/docs/notes16.dsh002.md`；
工作区交付副本 `outputs/repair/notes16-修复与学习指南.md` 本次已同步替换为短版（见 §七）。

---

## 三、`1653` 分解与 REPORT-001 更正

只读重算（`scripts/31_dsh_verify_final.py` C 段，数据集 SHA-256 `80b3f745…` 未变）：

| 量 | 实测 |
|---|---|
| 数据集全集 | 1717 = 224 术语 × 7 常规条件 + 149 cond7 |
| 非排除术语（去掉 8 个 `EXCLUDE`） | 216 |
| 非排除术语常规条件单元 | 216 × 7 = 1512 |
| 非排除术语 cond7 单元 | **141** |
| **非排除应有键数** | **216×7 + 141 = 1653** ✅ |
| 旧的 `224×7 + 85` | 数值也等于 1653，但两项都错：224 含 8 个排除术语；85 无来源（正确为 141） |

- `HANDOFF.md` §一.3 已写明正确分解，并加 ⚠️ "历史错误分解"说明（巧合使总数相同，只看总数发现不了）。
- `HANDOFF.md` §零 的"224 × 8 个 prompt 条件"改为"224 × 7 个常规条件（另加 cond7 149 条）"。
- `review/执行记录/DSH-REPORT-001.md` 顶部加 🛑 首轮未通过验收提示（结论/续跑命令由 002/短版指南替代），
  并在 §二 数据集的 `1653（= 224×7 + 85 个 cond7）` 与 §八.5 `lens_error 四条路径`
  两处就地标注"历史错误/与事实不符，以 002/003/004 为准"。

---

## 四、哈希与时间快照验收（只读）

### 4.1 27 个轮次起始文件

- 基准：`results/repair_20260917/dsh001/evidence/hashes_round_start.txt`（DSH-001 存证）。
- 复算：`scripts/31_dsh_verify_final.py` A 段 → `unchanged=27/27, mismatched=[], missing=[]`，**exit 0**。
- 第二次独立复算：`scripts/29_dsh_verify_round.py` → `original_hashes: {n_files: 27, status: unchanged}`，**exit 0**。

### 4.2 更早 `repair-backup/before.json` 的 47 个 raw 文件（**时间快照差异**）

- 快照：`/home/researcher/Documents/Codex/2026-09-17/new-chat/work/repair-backup/before.json`
  （只读），`utc = 2026-09-17T06:49:08.283746+00:00`（本地 14:49:08）。
- 复算结果：47 条中 **46 条 SHA-256 未变**；唯一不同：

| 文件 | 快照 SHA-256 | 当前 SHA-256 | 当前行数/唯一键 | mtime |
|---|---|---|---|---|
| `results/analysis/freegen_freegen-15bi.jsonl` | `f84cfd03…12301` | `cf79e5ee…a30d5` | **1653 / 1653** | 2026-09-17 14:49:41 +08:00 |

- 这是**时间快照差异**：文件 mtime（14:49:41）比快照时刻（14:49:08）晚约 33 秒；
  内容为 1653 条、与 DSH-001/002 审计一致。本报告**不宣称**"从最初快照起 47 个全部未变"，
  也**不臆断**该写入由谁执行——只记录两份快照的时间差与当前内容。
- 除该文件外出现任何差异，脚本按设计退出码 3；本次为 0。
- 完整逐条明细（含 47 条的 mtime/size/行数/唯一键）：
  `results/repair_20260917/dsh004/evidence/final_readonly_check.json`。

---

## 五、最终单测与只读证据校验（命令 / 退出码 / 日志）

全部在 `/workspace/term-sense-interp` 下执行，日志在
`results/repair_20260917/dsh004/logs/`：

| # | 命令 | 退出码 | 结果 | 日志 |
|---|---|---|---|---|
| 1 | `.venv/bin/python scripts/31_dsh_verify_final.py --json …/final_readonly_check.json` | **0** | 27/27 未变；47 条仅允许项不同；216×7+141=1653 | `…/dsh004/evidence/final_readonly_check.json` |
| 2 | `.venv/bin/python -m unittest discover -s tests -v` | **0** | Ran **45** tests, OK | `logs/01_unittest_all.log` |
| 3 | `.venv/bin/python -m unittest discover -s tests -p 'test_chat_position.py' -v` | **0** | Ran **19** tests, OK（003 定位/唯一匹配/fail-closed） | `logs/02_chat_position_19.log` |
| 4 | `.venv/bin/python -m unittest discover -s tests -p 'test_repair.py' -v` | **0** | Ran **26** tests, OK（含 002 比较失败退出、门禁非零退出、ambiguous 分支顺序、共享单字规则） | `logs/03_repair_failure_paths.log` |
| 5 | `.venv/bin/python scripts/29_dsh_verify_round.py --json …/round_verify_rerun.json` | **0** | 27 哈希 + 冻结输入 11 项 + 文档数字 19 项 + 旧 tag 前提全部 ok，`ALL CHECKS PASSED` | `logs/04_gate29_rerun.log` |
| 6 | `.venv/bin/python results/…/dsh003/evidence/verify_0p5b_chat_span.py --json …/chat_span_verification_rerun.json` | **0** | 1717/1717 唯一匹配、偏移 24、与旧实现逐条一致；4 个额外 tokenizer 全 1717/1717；`REQUIRED_CHECKS_PASSED=True` | `logs/05_chat_span_003.log` |

说明：

- **轮次结束复跑**：全部文档写完后再次运行第 1 条 → 同样 `ALL READ-ONLY CHECKS PASSED`，
  exit 0，明细 `evidence/final_readonly_check_round_end.json`、日志 `logs/06_round_end_check.log`。
- 第 6 条只加载 **tokenizer**（`AutoTokenizer.from_pretrained(..., local_files_only=True)`），
  **不加载任何模型权重**；数据集只读，SHA-256 `80b3f745…` 前后未变。
- 002 的失败退出测试以两种方式复核：① 单测里实际以临时文件触发
  `25_dsh_compare_extract.py` 键集不等（ValueError、退出码 1）与 `29` 非零退出路径；
  ② 复核 002 留下的实测证据：`gate_negative_test.txt`（门禁 exit 4）、
  `negative_tests.txt`（比较脚本 exit 1）、`old_tag_rejection.txt`（旧 tag 被拒）。
- 003 的定位测试 = 第 3、6 条；`before/after/diff` 快照与 1717 条明细保留在
  `results/repair_20260917/dsh003/`。

---

## 六、报告限制核对（防止把"未验证"说成"已验证"）

逐份核对 001/002/003 与短版指南后，以下限制**仍然成立**，本报告与摘要均不越界：

1. **instruct 历史产物没有 lens 字段**：DSH-001 当时只有 `02_extract_hf.py` /
   `02_extract_big.py` 写逐单元 `lens_error`；两个 instruct 提取器缺失，DSH-002 才补齐。
   **不得**把 1.5B/14B instruct 历史产物说成"已验证 lens"。REPORT-001 就地更正见 §三。
2. **instruct 历史 `margin_term` 没有 `term_span_status`**：003 的 chat-span 唯一匹配校验
   只保证"以后不再写错偏移"；对测过的 4 个 instruct tokenizer × 1717 条，旧偏移与新实现
   逐条相同，但**不能外推到未测模型**。
3. **历史结果未追溯修复**：big 末层 lens 未归一化、soft 候选插空格、patching 控制不匹配
   三项必须**新 tag 重跑**；item 均值等可由原数据重算的部分才已重算。
4. **14B instruct 未补跑**：缺失 1353 条只准备了冻结输入（1353 行、六项一致性检查），
   本轮未执行生成、未合并。
5. **语义层面仍空白**：`literal-v2` 只是字面标签；1.5B 有 41.7%（690/1653）落在
   `needs_review`；`semantic_verdict`/`semantic_label` 恒为 `not_reviewed`；
   30 条抽样**不是**已完成的独立人工盲审，**不是**准确率估计。
6. **行为读数不是翻译准确率、也不是机制证据**：README/HANDOFF 的"通过"均限于测量工具自洽；
   "模型是否本来知道但没有调用"本项目回答不了。
7. **五个自由生成产物仍无运行指纹**：历史运行身份只能标 `legacy_not_verified`。

---

## 七、产物、复制与状态文件

```
notes/16-修复与学习指南.md                                   ← 短版（最终教学文档）
review/history/notes16-修复与学习指南-20260917-1529.md       ← 旧长版归档（哈希 bb33586d…）
review/执行记录/DSH-REPORT-004.md                                     ← 本报告
review/执行记录/DSH-STATUS-004.json                                   ← 极简状态（结束时 complete + 报告路径）
outputs/repair/notes16-修复与学习指南.md                     ← 短版（工作区内副本）
outputs/repair/DSH-摘要-004.md                               ← 最终验收摘要（工作区内副本）
results/repair_20260917/dsh004/
  evidence/final_readonly_check.json                          ← 27+47+分解 只读重算明细
  evidence/final_readonly_check_round_end.json                ← 轮次结束复跑（exit 0）
  evidence/round_verify_rerun.json                            ← 29 号门禁复跑结果（exit_code 0）
  evidence/chat_span_verification_rerun.json                  ← 003 tokenizer-only 复跑（1717 条）
  logs/01…06                                                  ← 命令输出与退出码
```

关键文件 SHA-256（本报告定稿时）：

| 文件 | SHA-256 |
|---|---|
| `notes/16-修复与学习指南.md`（短版） | `9b5712950fb7b72eee3dc2661ff02623b308d5842afa7835d7f36aa1ea7ad3b9` |
| `outputs/repair/notes16-修复与学习指南.md` | `9b5712950fb7b72eee3dc2661ff02623b308d5842afa7835d7f36aa1ea7ad3b9`（与短版相同） |
| `review/history/notes16-修复与学习指南-20260917-1529.md`（旧版） | `bb33586de64fe7bfea045a47ea469ca14f8e1c6361177904d4d2a666d2cb86d6` |
| `outputs/repair/DSH-摘要-004.md` | `c229598b24cae7d2ead2690042b1e616faa45ccd7d9dad1a5c219d17bb3b0fa4` |

- 用户目录复制：目标 `/home/researcher/Documents/Codex/2026-09-17/new-chat/outputs/repair/`。
  结果见本文件末尾"复制状态"与 `review/执行记录/DSH-STATUS-004.json`。
- 未改动：`data/`、`models/`、`results/baseline|analysis|patching` 历史产物、
  全局/项目配置、其他 DSH 报告正文（001 只加提示与就地更正标注）。

---

## 八、剩余事项（交接）

1. **补跑 14B instruct 的 1353 条**：用冻结输入 + 新 tag `freegen-14bi-missing1353-v1`
   （命令在 `HANDOFF.md` §二.1），旧 300 条标 `legacy_not_verified`，两者**分开报告**。
2. **新 tag 重跑三项受影响历史结果**：big 末层 lens、含候选概率的提取、patching 新控制。
3. **人工填 30 条盲样本**（`review30_blind.json` 的 `semantic_label`），才有资格谈语义准确率。
4. **领域裁决** `bomb`/`plant`、`tank`/`tanker` 等候选问题；确认后建新数据版本并重算受影响单元。
5. 若要引用 instruct 的 `margin_term`：用新脚本重跑（会写 `term_span_status/reason/offset`），
   别用没有这些字段的旧产物。

---

## 复制状态

- 工作区内副本已就位（可直接点开/手动拖拽）：
  `outputs/repair/notes16-修复与学习指南.md`（短版）、`outputs/repair/DSH-摘要-004.md`（最终摘要）。
- 向 `/home/researcher/Documents/Codex/2026-09-17/new-chat/outputs/repair/` 的复制
  **未成功**：`cp` 被沙箱拒绝（`Operation not permitted`）；按流程升级
  `danger-full-access` 重试时返回"需要审批但无审批通道"，故未能写入工作区外目录。
  与 DSH-002 遇到的情况相同；两份文件已在工作区等价位置备好，可由有写权限的会话或用户手动复制。
- 状态文件 `review/执行记录/DSH-STATUS-004.json` 记录同一结论（`status: complete`、
  报告路径与"外目录复制被拒"备注）。
