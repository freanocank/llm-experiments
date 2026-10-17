> 历史材料：状态、数字与旧命令可能过时。当前入口为[实验导读](../../实验导读.md)；本文件保留用于追溯。

# DSH-REPORT-002 · 第 2 轮执行报告（回应 Codex 退回意见）

> 任务书：`review/执行记录/DSH-TASK-002.md`　执行者：DSH（headless 会话）　2026-09-17
> 结论一句话：**退回意见 1–8 条逐条修正完毕；每条都给了修正位置、依据与可复现命令；
> 没有复跑任何"无关模型"（只重跑 0.5B 烟测）；原始/历史 27 个文件 SHA-256 逐条复核未变。**
>
> ⚠️ 本报告里的"通过"只表示**测量工具自洽、文档与数据一致**，
> **不**表示任何语义结论被验证，也**不**表示这个研究项目已经"全部修复"。
> 所有 AI 复核都不是人工独立盲审（见第七节）。

---

## 一、退回意见 → 修正位置对照（逐条）

| # | Codex 意见 | 修正位置 | 依据/证据 |
|---|---|---|---|
| 1 | HANDOFF 顶部仍引用 8.8%→55.6%；续跑给旧 tag 且承诺自动追加；缺冻结输入与检查；22 CLI 未核 | `HANDOFF.md` §零/§一/§二.1/§二.2；新增 `scripts/27_dsh_make_missing_dataset.py` | 见 §二 |
| 2 | notes/16 第一例错误：子串包含推不出"水壶→药水"；"包含可逆"不成立；两规则混用；伪代码 ambiguous 不可达 | `notes/16` §1.1（重写，含新表与伪代码）；`scripts/28_dsh_verify_claims.py` A 段 | 见 §三 |
| 3 | 650+249+879+64≠1653；实际 needs_review 是 690；不得混 instruct 的 879 | `notes/16` §1.1 数字表；`scripts/28_…` B 段；门禁 `scripts/29_…` | 见 §四 |
| 4 | 平均数例子必须讲 `mean(a+b)/2` 多除一次；3.7818/0.6707；长度归一化是另一件事 | `notes/16` §1.2（重写）；`scripts/28_…` C 段 | 见 §五 |
| 5 | bomb/tank 例子要按句义讲；删"违反统计独立性"；不必说改 gold 就废掉全部历史；只列待人工确认 | `notes/16` §2.1/§2.2 | 见 §六 |
| 6 | cond6 两候选断言要查实；措辞/信息量/长度是混杂但不得无证据说"总是更长"；不得恢复单因果 | `notes/16` §1.3（重写，含实测表）；`scripts/28_…` D 段 | 见 §七 |
| 7 | 历史受影响清单漏 4 项（big 末层 lens、soft 空格、patching 控制、item 均值）；分"可重算/需重跑"；30 条不是盲审；核验字段名 | `notes/16` §4.1/§4.2/§2.3；`results/…/dsh002/evidence/historical_patching_control_audit.json` | 见 §八 |
| 8 | 23–26 脚本要有断言、比较失败退出非零；为缺失输入留检查证据；保存 diff、报告、复制给用户 | `scripts/25/26/29`；`tests/test_repair.py`（新增 `DSH002Tests`）；`results/…/dsh002/diff/`；`outputs/repair/` | 见 §九 |

---

## 二、第 1 条：HANDOFF 顶部结论与续跑方案

### 2.1 删掉不可靠的行为比例

- `HANDOFF.md` §零 的"一句话结论"原先写"**给术语表能大幅把模型推向游戏义
  （行为口径 8.8% → 55.6%）**"。这两个数来自 `README.md` §0 的**旧四分类 + 子串判定**表
  （该表自己上面就挂着"这张表是修复前产物的旧口径……不能用新口径重新宣称"的警告），
  与紧随其后的警告**自相矛盾**。
- 现在顶部结论改成只讲**首 token 读数的条件排序**（术语表 > 语境 > 框架），
  并新增第 ③ 条警告：**不要引用"8.8% → 55.6%"这类"准确率"跳变**。

### 2.2 旧 tag 续跑是错的（实测复现）

`_run_guard.prepare_run` 第 70-71 行：

```python
if output.exists() and not manifest.exists():
    raise RuntimeError(f"保留旧产物 {output.name}：没有运行指纹，不能混入新结果。请使用新 tag。")
```

实测（证据 `results/repair_20260917/dsh002/evidence/old_tag_rejection.txt`）：

```
输出文件存在 = True  运行指纹存在 = False
结论：被拒绝 → RuntimeError: 保留旧产物 freegen_freegen-14bi.jsonl：没有运行指纹，不能混入新结果。请使用新 tag。
```

补充实测：**六个 `freegen_*` 产物全部没有 `.run.json`**
（`for t in ...; do [ -f results/analysis/freegen_$t.run.json ] ...` → 全 NO）。
所以 HANDOFF 里"会自动断点续跑、不用加 `--force`"整段已删除，
"跑完请用新 tag 重判，不要直接改旧行"这种含糊说法也一并删除。

### 2.3 新的冻结输入（只准备，不跑 14B、不合并）

新增 `scripts/27_dsh_make_missing_dataset.py`，产物：

| 产物 | 值 |
|---|---|
| 冻结输入 | `results/repair_20260917/dsh002/frozen/dataset_freegen-14bi-missing1353-v1.jsonl`（1353 行） |
| 记录指纹（`IDENTITY_FIELDS` 排序后 SHA-256） | `c7d2c3c00d2eca28f153eb9de5661dc199da936bd46a35ea9654c81a075ef1bd` |
| 缺失键集合指纹 | `2257e69fd91ca7ae963efd8d618a498b3de91b89d7c21f36664ec304c7777c25` |
| 源数据 SHA-256 | `80b3f7459bd411303dbfcf9619d39508787cf7c7807858174e8062b8ba79977f`（`data/processed/dataset.jsonl`） |
| 旧结果 SHA-256 | `35f1ba731ec6c157d9d683e74459e59a51ffdf2f3f8a83ba3efa2c418cd12686`（`freegen_freegen-14bi.jsonl`） |
| 冻结文件 SHA-256 | `2406bb28055f97f7…`（完整值见 `.meta.json`） |
| 排除项 | `burst, drop, flash, life, lock, push, skip, tempo`（8 个） |

命令：`.venv/bin/python scripts/27_dsh_make_missing_dataset.py --tag freegen-14bi-missing1353-v1 …`

**六条检查全部通过**（脚本内是硬 `raise`，不过就不出文件）：

| 检查 | 结果 |
|---|---|
| `frozen_unique_keys`（1353 行 = 1353 唯一键） | ✅ |
| `mutually_exclusive_with_old`（缺 ∩ 旧 = ∅） | ✅ |
| `union_equals_expected`（缺 ∪ 旧 = 1653） | ✅ |
| `old_is_subset_of_expected` | ✅ |
| `frozen_is_subset_of_expected` | ✅ |
| `no_excluded_terms_in_frozen` | ✅ |

### 2.4 新旧结果的报告纪律（写进 HANDOFF §二.1）

- 新 tag `freegen-14bi-missing1353-v1` 的结果带真实运行指纹 → 身份已验证；
- 旧 300 行标 `legacy_not_verified` → 只作历史对照；
- **两者分开报告，不合并成一个比率**；命令本轮**未执行**（任务书要求只准备）。

### 2.5 `22_freegen_summary.py` 的 CLI 已核对

`--help` 实际输出只有 `--files / --out-dir / --sample-source / --seed`。
HANDOFF 里给的命令正是这四个；同时把"一把梭 `--files results/analysis/freegen_*.jsonl`"
改成显式只给一个文件，避免把只跑了一半的 14bi 混进汇总。

---

## 三、第 2 条：notes/16 第一例（两条旧规则，不是一条）

### 3.1 到底哪条规则造成哪个假阳性（实测）

| 输入 | 日常/游戏候选 | 共享单字规则（`21_freegen`） | 双向子串规则（`16_wordlevel`） |
|---|---|---|---|
| `一个水壶` | `水壶` / `药水` | **两边都命中**（`len<=2` + 共享"水"） | 只命中 `水壶` |
| `不是药水` | `水壶` / `药水` | 只命中 `药水` | 只命中 `药水`（`药水 ⊂ 不是药水`） |

- 所以"子串包含让『一个水壶』命中『药水』"**是错的**：两者互不包含；
  `一个水壶` 之所以会被算成命中 `药水`，只可能是**共享单字规则**
  （`len(out)<=2 and set(out)&set(cand)`）。
- 上一版说"『包含』这个关系是可逆的"也不成立：
  `候选 ⊂ 输出` 与 `输出 ⊂ 候选` 是**两个方向**，不是"可逆"。

### 3.2 真实触发样例（不是玩具）

- 共享单字规则：1.5B 的 1653 行里**只有这条规则**（前缀/共享二字词都不成立）
  才被判成命中的有 **393 行**（旧标签 everyday 312 / gaming 81）。
  去重后的真实例子：`诱饵`（鱼饵/诱敌 → 旧判 everyday，新判 needs_review）、
  `锚`（船锚/守点 → 旧判 everyday，新判 needs_review）、
  `存钱`（银行/存资源 → 旧判 gaming，新判 needs_review）。
- 双向子串规则：在 `wordlevel_*.jsonl` 上真实触发 2438 条；
  纯子串（前缀/共享字都解释不了）1 条：Yi-9B 的 `push`，输出 `推`（候选 `推` / `推进兵线`）。
  另外 `snowball` 这类**一个候选包含另一个**（`雪球` ⊂ `滚雪球式扩大优势`）会让
  **两个方向同时成立**，旧 `gen_pick` 只能落 `"both"` 再由 `if` 顺序硬分。

### 3.3 伪代码分支顺序

- 真实代码 `_evaluation.py` 顺序正确：`empty` → `answer == e == g`（ambiguous）
  → `answer == g` → `answer == e` → `no_chinese` → `needs_review`。
- 上一版 notes/16 的伪代码把 `ambiguous_candidates` 放在两个单候选判断**之后**，
  那样这个分支**永远不可达**。已按真实代码改正，并加测试断言
  （`DSH002Tests.test_ambiguous_branch_is_reachable_and_first`，断言比较语句顺序）。
- 上一版 §七 速查表里"准确率 55%"也已改掉（见 §四）。

---

## 四、第 3 条：1.5B 的数字必须从实际侧车重算

`results/repair_20260917/freegen_freegen-15b.literal-v2.jsonl` 现算（`scripts/28_…` B 段）：

| 标签 | 条数 | 占 1653 |
|---|---|---|
| `exact_everyday_candidate` | 650 | 39.3% |
| `exact_gaming_candidate` | 249 | 15.1% |
| **`needs_review`** | **690** | **41.7%** |
| `no_chinese` | 64 | 3.9% |
| 合计 | **1653** | 100%（`equalities_n = True`） |

- 上一版写的 `needs_review = 879` 是 **`freegen-15bi`（1.5B-instruct）** 的数，
  两个文件行数都是 1653，但分布完全不同（15bi：517/181/879/76）。
- 顺带给出旧口径对照：同一批 1653 行用旧四分类判，`everyday+gaming = 1267 = 76.6%`；
  **这个数也不可引用**（宽松规则产物），文档里明确写了这一点。
- 门禁 `scripts/29_dsh_verify_round.py` 把这四个数（650/249/690/64）、
  41.7%、899、1653 全部钉成断言：文档改了而数据没改 → 退出码 4。

---

## 五、第 4 条：item 方差的真正 bug

- 备份代码（`repair-backup/scripts/20_item_variance.py:160`）：`eff = st.mean(a + b) / 2`。
- 现在（`scripts/20_item_variance.py:180`）：`eff = st.mean(a + b)`。
- 玩具：`a=[4], b=[6]` → 正确 5，旧代码 2.5（多除一次）。
- 真实（`itemvar-15b`，n=79）：

| 量 | 正确 | 旧代码 |
|---|---|---|
| 效应量 | **+3.7818** | +1.8909 |
| item 方差 | 2.5364 | 同 |
| 比值 item/效应 | **0.6707** | 1.3414 |

- 旧运行日志留证：`results/logs/itemvar_15b.log` 里就是 `效应量 = +1.89`、`比值 = 1.34`。
- 文档明确写：本次修正**没有**把结论从"合格"翻成"不合格"（0.67 与 1.34 都在 0.5 以上），
  但任何按比值大小说话的表述都会差一倍；比值本身是描述性统计、无通用合格线。
- **长度归一化被拆成独立小节**：它是"选哪个测量定义"，不是"算错了"；
  不能称它必然错误、不能与平均 bug 混为一谈、也不能绝对规定"不报效应量"——
  规则改成"**同一口径内比较，跨口径只报排序/同向率，并注明口径**"。

---

## 六、第 5 条：bomb / tank 的候选问题

- 按句义重写：`bomb` 出现在 `attackers planted bomb at second site` 里指的是**炸弹（物品）**，
  而 gold 的游戏义候选 `下包点` 是**地点**——这是**语义标注是否恰当**的问题；
  `plant → 下包` 有同源的"放置/地点"混淆。
- `tank`：在承伤句里译成"坦克/坦克位"**可能本来就是对的**，
  它与 `tanker`（游戏候选 `坦克位`）候选首 token 相同，属于**词表构造问题**。
- **删除**上一版"两个术语的读数不独立，这违反'每个单元是独立样本'的统计假设"。
  本项目的推断统计没有建立在"候选互不重叠"这个前提上，也没有做过独立性检验；
  候选重叠只是**让跨术语解读变复杂**。
- **删除**"改一个 gold，已有全部结果立刻不可比"的绝对说法。
  现在写的是：处理办法是**重算受影响的单元并单独报告**，旧数据原样保留并标注版本，
  不是"全部报废"。
- 全节只列**待领域人工确认**，不动 gold。

---

## 七、第 6 条：cond6 − cond7 的措辞

实测 149 对单元（`scripts/28_…` D 段）：

| 说法 | 结论 |
|---|---|
| cond6 同时含两个**完整候选串** | ✅ 149/149 |
| cond7 一个完整候选串都不含 | ✅ 149/149 |
| cond7 排除词面提示 | ❌ 不成立：日常首 token 4/149、游戏首 token 25/149、任一 **29/149** |
| cond6 更长 | ❌ 无证据：字符数差均值 **−1.7**（sd 3.3），**96/149 cond6 反而更短** |

- 上一版表格里"信息量与句长：更长、更具体"**方向写反了**，已删；
  混杂改写为**"候选串是否出现"+"是否把两个义项并列对照"**两件事（句子 149/149 相同）。
- 博客例句仍是"只报差值、不归因"，**没有**恢复"写候选导致增益"的单因果说法；
  速查表里"照抄占了 42%"→"含完整候选说明的增益比无完整候选说明高 X nats（条件差值）"。

---

## 八、第 7 条：补上 4 个历史受影响项，并分"可重算/需重跑"

### 8.1 补上的 4 项

| 项 | 具体问题 | 归类 |
|---|---|---|
| **big extractor 历史末层 lens 未归一化** | 旧 `02_extract_big.py` 对最后一层 block 输出传 `already_normed=True`，**少做一次 RMSNorm**；且 `L=n_layers` 与 `L=n_layers-1` 抓的是同一个张量 | **需新 tag 重跑**（原始 hidden 未存，无法事后补算） |
| **原 soft 候选插入空格** | 旧 `02_extract_hf.py` 用 `prompt + " " + cand` 算 `margin_first_soft`（base 各尺度都受影响） | **需新 tag 重跑**：历史 `everyday_logprobs/gaming_logprobs` 是按错切 token 记的 |
| **patching 880 无效末层及不匹配控制** | 旧 `04_patch_hf.py`/`04_patch.py`：① 末层 `usable_layer=False` 共 **880 行**（`exp224` 7040 行中的 L27）；② 控制向量位移长度是干预向量的 **4–44 倍**（L0：0.510 vs 21.681/22.618）；③ 无 self-patch 基线；④ 越界层号**静默丢弃** | **可由原数据量化的部分已量化**（`interv_dist`/`base_norm` 都在）；**修正后的对比必须新 tag 重跑** |
| **item 均值** | `mean(a+b)/2` 多除一次 | **可由原数据重算**（已做，见 §五） |

patching 量化的证据文件：
`results/repair_20260917/dsh002/evidence/historical_patching_control_audit.json`
（两个产物 × 8 层 × 4 模式，含 `ratio_rand_over_src` / `ratio_donor_over_src` /
末层 `usable_layer=False` 行数）。

### 8.2 30 条复核对：字段名核验 + 不是盲审

- `review30_blind.json` 实际字段：
  `case_id / term / sentence / everyday_candidate / gaming_candidate / generation / semantic_label / reason`。
  **没有编造字段**；供人填的是 `semantic_label`（恒 `"not_reviewed"`）与 `reason`。
- 分组 key 在 `review30_key.json`：
  `case_id / source / condition / term / legacy_judge / literal_label`。
- 逐条产物里的字段名是 **`semantic_verdict`**（恒 `not_reviewed`），
  与盲样本的 `semantic_label` **不是同一个字段**，文档里专门写了这一条。
- 明确写：30 条是**分层抽样样本（每条件最多 10 条）**，
  **不是**"已完成的独立盲审"，**不是**全体 1653 条的准确率估计。

---

## 九、第 8 条：让检查能失败 + 证据

### 9.1 脚本改动

| 脚本 | 改动 | 失败行为 |
|---|---|---|
| `25_dsh_compare_extract.py` | 新增 `--strict` / `--atol` / `--layer-atol`；`key_set_equal` 由实际比较得出（不再硬编码 `True`）；"只有一侧写了某字段"也算问题；层采样不同时按 `lens_layers` 取**交集**；`lens_error` 缺失/非有限、`term_pos` 回归、`readout_pos` 漂移都算问题 | 键集不同 → `raise`（退出码 1）；`--strict` 且有问题 → `return 1` |
| `26_dsh_smoke_verify.py` | 所有检查落成布尔断言（patching self-patch 零基线、位移匹配容差、末层 `usable_layer` 全 False、wordlevel 标签一致性、两份对拍报告 `problems_count==0`） | 任一断言失败 → 退出码 1（`--no-strict` 才只报告） |
| **新增 `29_dsh_verify_round.py`** | 本轮门禁四件套：原始哈希(2) / 冻结输入(3) / 文档数字(4) / 旧 tag 前提(5) | 各自对应非零退出码 |

### 9.2 负向自检（证明"能失败"）

| 负向测试 | 结果 |
|---|---|
| 把 `claim_recheck.json` 的 `needs_review` 改成上一版抄错的 `879` | 门禁退出码 **4**，报 `['15b_needs_review_690']`（`evidence/gate_negative_test.txt`） |
| 把 patching 的 `term_self.shift` 改成 `0.5`（破坏零基线） | `26` 退出码 **1**，报 `['patching.self_patch_shift_near_zero']`；随后已按字节还原该产物（`evidence/negative_tests.txt`） |
| 对拍时给一个只有 2 条键的产物 | `25` 抛 `ValueError: 键集不同…` 并退出码 **1** |

### 9.3 本轮必要缺失输入的检查证据

- 冻结输入：`evidence/missing_dataset_report.json`（六条检查 + 全部 SHA-256）；
- 门禁复算：`evidence/round_verify.json`（四条 `status: ok`，`exit_code: 0`）；
- 数字重算：`evidence/claim_recheck.json`（A/B/C/D 四段，文档每个数字的来源）；
- 旧 tag 拒绝：`evidence/old_tag_rejection.txt`。

### 9.4 为"四个提取器字段一致"补的真实修复

DSH 001 声称"四条路径都加了逐单元 `lens_error`"，实测**只有两条**：
两个 instruct 提取器写的是 `lens_error` 缺失（`25 --strict` 直接报出来）。
本轮补齐：

- `02_extract_instruct.py`：`output_hidden_states=True` + `already_normed=True` 自校验；
- `02_extract_instruct_big.py`：**不打开 `output_hidden_states`**（14B 会撞 MPS 墙），
  改为在 `model.model.norm` 上挂 hook 只取末位向量；
- `02_extract_hf.py`：补写 `lens_layers`（否则曲线无法按层号对齐），
  并停止自行计算 `margin_first_soft` / `margin_seq_norm`（见 §八）。

重跑 0.5B 烟测（**5 次真实运行，全部 exit 0**；另有 1 次被 `_run_guard` 正确拒绝，见下方说明）：

| 命令 | 退出码 | 关键数字 |
|---|---|---|
| `02_extract_hf.py --tag dsh002_smoke_hf --limit 8` | 0 | `lens_error` max **1.717e-05**（n=8）；此版本还没有 `lens_layers` |
| `02_extract_hf.py --tag dsh002b_smoke_hf --limit 8`（补 `lens_layers` 后重跑） | 0 | `lens_error` max **1.717e-05**（n=8），`lens_layers` 1..24 |
| `02_extract_big.py --tag dsh002_smoke_big --limit 8` | 0 | 同上 **1.717e-05** |
| `02_extract_instruct.py --tag dsh002_smoke_15bi --limit 8` | 0 | `lens_error` max **2.003e-05**（DSH 001 时该字段缺失） |
| `02_extract_instruct_big.py --tag dsh002_smoke_15bi_big --limit 8` | 0 | 同上 **2.003e-05** |
| `25 --strict` base 对拍（hf vs big） | 0 | `margin_readout/term_end/readout_pos/prompt_len` Δ=0；`margin_by_layer` Δ=1.43e-06（共同层） |
| `25 --strict` instruct 对拍 | 0 | 同上，`problems_count = 0` |
| `26` 断言汇总（第一次，指向 DSH 001 的旧对拍报告） | 1 | **故意暴露** DSH 001 的 base 对拍报告 `problems_count=2`（那两个字段只有 HF 侧有）；改用新对拍报告后 → 0 |
| `26` 断言汇总（最终） | 0 | 全部断言通过 |
| `28` 数字重算 | 0 | 见 §三–§七 |
| `29` 门禁 | 0 | `ALL CHECKS PASSED` |

> 说明：`dsh002_smoke_hf` 这个 tag 在加 `lens_layers` 之前跑过一次，
> 重跑时被 `_run_guard` 的"产物存在但指纹……"保护拒绝（**这正说明门禁在工作**），
> 因此改用新 tag `dsh002b_smoke_hf`。旧产物未删、未改。

### 9.5 单测

`.venv/bin/python -m unittest discover -s tests -v` → **Ran 45 tests, OK**（exit 0）。
新增 `DSH002Tests` **6 项**：ambiguous 分支顺序、两条旧规则各自的反例、
instruct 提取器必须写 `lens_error`、`instruct_big` 不得打开 `output_hidden_states`、
空格拼候选不得回归、`25` 键集不同必须非零退出、`26/29` 有失败路径
（最后两项合并在 `test_gate_scripts_can_exit_nonzero` 里）。

### 9.6 产物、diff 与复制

```
results/repair_20260917/dsh002/
├── frozen/            dataset_freegen-14bi-missing1353-v1.jsonl + .meta.json
├── evidence/          missing_dataset_report.json / claim_recheck.json / round_verify.json
│                      historical_patching_control_audit.json / old_tag_rejection.txt
│                      base_hf_vs_big_strict.json / instruct_hf_vs_big_strict.json
│                      verify_summary.json / gate_negative_test.txt / negative_tests.txt
├── logs/              25/26/28 的完整 stdout（含退出码）
├── diff/              scripts_dsh002.unified.diff（2509 行，含 3 个新脚本）
│                      HANDOFF.dsh002.unified.diff（381）/ tests.dsh002.unified.diff（135）
│                      sha256.txt
└── docs/              notes16.dsh002.md（本轮定稿快照）
```

- diff 基准 = `results/repair_20260917/dsh001/scripts_before_dsh001/`（上一轮修改前副本），
  所以这份 diff 覆盖 **DSH 001 + DSH 002 两轮的全部代码改动**。
- ⚠️ **如实记录一个缺口**：DSH 001 没有给 `notes/16` 留"改前副本"
  （`dsh001/` 下只有 HANDOFF/README/notes15/cond7_final 的 before 文件），
  所以无法生成 notes/16 的 unified diff；本轮的定稿快照存在 `diff/../docs/notes16.dsh002.md`，
  上一版全文留在 `review/执行记录/DSH-REPORT-001.md` §五的摘要里。
- 复制到 `/home/researcher/Documents/Codex/2026-09-17/new-chat/outputs/repair/`：
  `notes16-修复与学习指南.md`（学习指南）与 `DSH-摘要-002.md`（精简验收摘要）。
  ⚠️ **该目录在会话工作区之外，`cp` 被沙箱拒绝**（`Operation not permitted`；
  升级审批通道不可用）。已把两份文件放在**工作区内可直接点开的等价位置**：

  ```
  outputs/repair/notes16-修复与学习指南.md
  outputs/repair/DSH-摘要-002.md
  ```

  用户可自行拖到 `…/new-chat/outputs/repair/`，或由有写权限的会话复制。

---

## 十、验收对照

| 验收要求 | 结果 |
|---|---|
| 上列错误逐条给修正位置与依据 | ✅ 本文 §一 对照表 + §二–§九 |
| 不复跑无关模型 | ✅ 只在本地 0.5B / 0.5B-Instruct 上重跑 4 个烟测（新 tag）；未启动 14B、未下载、未并行加载 |
| 原历史数据 SHA256 不变 | ✅ `scripts/29_dsh_verify_round.py` 逐条比对 27 个文件 → `unchanged`（且该检查本身带非零退出码） |
| 报告仍存在的限制 | ✅ 见 §十一 |
| 不把研究项目称作全部修复或已验证科学结论 | ✅ 全文口径：只声明"测量工具自洽 + 文档与数据一致" |

---

## 十一、仍存在的限制（不做掩饰）

1. **没有跑 14B**：缺的 1353 个单元只准备了输入，没有生成，也没有合并。
2. **主结论仍未做新 tag 重跑**：§八 列的 big 末层 lens、soft 空格、patching 控制
   三项都必须重跑才算修复；本轮只做了"量化 + 修脚本 + 小模型验证"。
3. **历史运行身份无法追认**：六个 `freegen_*` 与全部 `exp224*` 都没有 `.run.json`，
   只能标 `legacy_not_verified`。
4. **语义层面仍然空白**：`literal-v2` 只给字面标签；1.5B 有 41.7% 落在
   `needs_review`，`semantic_verdict` 恒 `not_reviewed`；30 条盲样本**没有人填**。
5. **本文所有"通过"都只是工程自洽**：两条实现给同一读数、控制变量到位、
   自校验误差在容差内——**不构成任何语义或机制结论**。
6. **`margin_by_layer` 的对比是"共同层"口径**：base 的 HF 提取器算全部 24 层、
   big 提取器默认抽样 13 层，两者只在交集上比较（已在报告里写明）。
7. **未做**：候选重叠的领域裁决、`notes/16` 的 unified diff（DSH 001 没留副本）、
   整词口径历史产物的重跑。
