> 历史材料：状态、数字与旧命令可能过时。当前入口为[实验导读](../../实验导读.md)；本文件保留用于追溯。

> **2026-09-17 最终更新：本轮补完已完成，15/15项独立核验通过，失败0、缺失0。14Bi新1353与旧300交集0、并集1653。当前权威验收入口：`results/completion/FINAL_REPORT.md`。下文旧交接中的“尚未补跑/需重跑”是历史状态；候选语义与人工盲审仍未完成。**

# 交接文档（2026-09-17 15:25，DSH 002 修订）

> **协作偏好更新：** 用户已取消 DSH 混合架构，后续由 Codex 直接负责规划、执行与验收。既有 DSH 文件仅作为历史记录。
> **给接手的人。** 只写"现在在哪、缺什么、怎么接着做、哪些数字不能再用"。
> 📘 **学习入口（唯一主入口）**：[项目学习指南](/workspace/term-sense-interp/docs/历史/学习材料/体系化学习笔记-本轮整理前.md)（零基础一次读完）；`notes/00/04/10` 已标历史版本，
> `notes/16-修复与学习指南.md` 为修复专题附录。
> 上一版（14:50）归档在 `review/history/HANDOFF-20260917-1450.md`；
> DSH 001 版归档在 `results/repair_20260917/dsh001/HANDOFF.md.before_dsh001`。
> 本版按 Codex 验收意见（`review/执行记录/DSH-TASK-002.md`）修正了**顶部结论**、
> **续跑方案**与**历史受影响清单**。
> 结论看 `notes/阶段报告/15-最终结论汇总.md`（顶部有更正提示）；
> 方法与三个"为什么"看 **`notes/16-修复与学习指南.md`**；
> 本轮改了什么、证据在哪看 **`review/执行记录/DSH-REPORT-002.md`**。

---

## 零、一分钟看懂这个项目

**问题**：模型把游戏术语翻错时，是**压根不知道**这个领域义项，还是**知道但没调用**？

**做法**：224 个多义游戏术语 × 7 个常规 prompt 条件（另加 cond7 干净解释条件 149 条）× 8 个模型，
看"两个义项候选的 logit 差"怎么随条件变化。

**一句话结论**：**在 4 个尺度的首 token 读数上，条件的排序一致且稳定——
术语表 > 语境 > 框架；"译法 vs 解释"的差距随规模缩小到接近 0。
但本项目的读数都是"哪个候选概率高"的**行为指标**，
既不是翻译准确率，也没有机制证据；"模型是不是早就知道"这个问题本项目回答不了。**

> ⚠️ **三条表述必须改写**（DSH 001/002 实测确认）：
> ① 旧自由生成的"命中率/准确率"是**旧四分类 + 子串/共享字判定**算的，**不能引用**；
> 现行口径是保守字面匹配（literal-v2），1.5B 上 41.7% 的输出落在 `needs_review`。
> ② `cond6 − cond7` 的"照抄比例"是**条件差值**，两个条件同时改了措辞/信息量/句长，
> **不能归因给"照抄"**，也不能说 cond7 排除了词面提示。
> ③ **不要引用"8.8% → 55.6%"这类"准确率"跳变**。来源是上面第 ① 条的旧口径表，
> 既没有语义判定，也没有经过保守重判；本项目只能报"与候选**字面一致**"的比例。

---

## 一、产物清单（含 DSH 001/002 实测的真实覆盖）

### 1.1 基线（各 1568 行 + cond7）

| 产物 | 行数 | 说明 |
|---|---|---|
| `results/baseline/exp224-05b.jsonl` | 1568 | Qwen2.5-0.5B base |
| `results/baseline/exp224.jsonl` | 1568 | 1.5B base |
| `results/baseline/exp224-7b.jsonl` | 1568 | 7B base |
| `results/baseline/exp224-14b.jsonl` | 1568 | 14B base（多次续跑完成） |
| `results/baseline/exp224-05b-instruct.jsonl` | 1568 | 0.5B chat |
| `results/baseline/exp224-15b-instruct.jsonl` | 1568 | 1.5B chat |
| `results/baseline/exp224-7b-instruct.jsonl` | 1568 | 7B chat |
| **`results/baseline/exp224-14b-instruct.jsonl`** | **1717** | 14B chat + cond7（唯一含 cond7 的基线文件） |

### 1.2 cond7（干净解释）

六产物终稿：`results/analysis/cond7_final.md`（**顶部有更正提示**）。

### 1.3 行为口径（自由生成）——**逐个文件核对过键覆盖**

判定以**文件内 `(term, condition)` 键集合**为准，不看行数。非排除术语的应有键数 = **1653**
（= **216 个非排除术语 × 7 个常规条件 + 141 个 cond7**；数据集全集 1717 = 224×7 + 149）。

> ⚠️ **历史错误分解**：旧文档写过的 `1653 = 224×7 + 85` 两项都对不上——
> 224 含 8 个排除术语（应为 216），而非排除术语的 cond7 是 **141** 条（85 无来源）。
> 巧合的是两个式子数值都等于 1653，所以只看总数发现不了。实测复算见
> `review/执行记录/DSH-REPORT-004.md` §2（只读数据集重算）。

| 产物 | 行数 | 唯一键 | 缺失键 | 状态 |
|---|---|---|---|---|
| `freegen_freegen-05b.jsonl` | 1653 | 1653 | 0 | ✅ |
| `freegen_freegen-05bi.jsonl` | 1653 | 1653 | 0 | ✅ |
| `freegen_freegen-15b.jsonl` | 1653 | 1653 | 0 | ✅ |
| **`freegen_freegen-15bi.jsonl`** | **1653** | **1653** | **0** | ✅（旧交接说"缺 353"已过时） |
| `freegen_freegen-14b.jsonl` | 1653 | 1653 | 0 | ✅ |
| **`freegen_freegen-14bi.jsonl`** | **300** | **300** | **1353** | 🟡 **需要新 tag 补跑，不能续跑** |

复现：`.venv/bin/python scripts/23_dsh_audit.py`

> **六个自由生成产物全部没有 `.run.json` 运行指纹**（实测：`ls results/analysis/freegen_*.run.json`
> 无匹配）。也就是说它们的**历史运行身份全部未验证**，任何基于它们的数字都只能当方向性参考。

### 1.4 其他

| 产物 | 说明 |
|---|---|
| `results/analysis/itemvar_itemvar-15b.jsonl` / `item_variance_audit.md` | item 方差实验（81 词 × 2 句） |
| `results/analysis/miss_507_audit.md` | 528 条未命中三分类 |
| `results/analysis/wordlevel_exp224{,-7b,-14b}.jsonl` | 整词口径（P32 稳健性） |
| `results/patching/exp224{,-7b}.jsonl`、`summary.json` | patching 历史产物，各 7040 行（**旧控制设计，见 §二.5**） |
| `results/repair_20260917/` | literal-v2 重判产物 + 汇总 + 盲样本 |
| **`results/repair_20260917/dsh001/`** | DSH 001 全部证据、烟测产物、修改前副本、unified diff |
| **`results/repair_20260917/dsh002/`** | DSH 002 证据：缺失单元冻结输入、历史问题量化、文档修正 diff、本轮门禁输出 |
| **`results/repair_20260917/dsh003/`** | DSH 003 证据：chat 模板术语位唯一匹配校验、before/after/diff、1717 条 tokenizer 验证 |
| **`results/repair_20260917/dsh004/`** | DSH 004 只读验收：27 哈希 + 47 快照 + 1653 分解重算、门禁复跑、命令日志 |
| **`outputs/repair/`** | 短版学习指南 `notes16-修复与学习指南.md` 与最终摘要 `DSH-摘要-004.md`（给用户点开；工作区外的 `…/new-chat/outputs/repair/` 被沙箱拒绝，需手动复制） |
| **`review/执行记录/DSH-REPORT-004.md`** | 最终验收报告：命令/退出码/限制/剩余事项 |

---

## 二、还差什么（按优先级）

### 🔴 1. 用**新 tag** 补跑 14B-instruct 自由生成（历史产物缺 1353 条）

> **旧写法已作废。** 旧文档让接手的人用旧 tag `freegen-14bi` 续跑，并承诺"会自动断点续跑"。
> **这是错的**：`scripts/_run_guard.py` 第 70-71 行规定——
> 输出文件已存在但**没有运行指纹**时直接 `RuntimeError`，拒绝写入。
> 实测复现见 `results/repair_20260917/dsh002/evidence/old_tag_rejection.txt`：
> `RuntimeError: 保留旧产物 freegen_freegen-14bi.jsonl：没有运行指纹，不能混入新结果。请使用新 tag。`

**正确方案**：新 tag + 只含缺失 1353 个单元的新数据集（已由 DSH 002 冻结好，本轮**只准备、不执行**）。

冻结输入（1353 行，逐字节取自 `data/processed/dataset.jsonl`）：

```
results/repair_20260917/dsh002/frozen/dataset_freegen-14bi-missing1353-v1.jsonl
sha256  2406bb28055f97f7…（完整值见同目录 .meta.json 与缺失报告）
记录指纹 c7d2c3c00d2eca28f153eb9de5661dc199da936bd46a35ea9654c81a075ef1bd
缺失键集合指纹 2257e69fd91ca7ae963efd8d618a498b3de91b89d7c21f36664ec304c7777c25
```

证据与检查（`results/repair_20260917/dsh002/evidence/missing_dataset_report.json`）：

| 检查 | 结果 |
|---|---|
| 冻结输入唯一键 = 行数 | ✅ 1353 = 1353 |
| 与旧结果**互斥**（`missing ∩ old = ∅`） | ✅ |
| **并集** = 应有全集（`missing ∪ old = 1653`） | ✅ |
| 旧结果是应有全集的子集 | ✅ |
| 冻结输入不含 8 个排除术语 | ✅ |
| 源数据 SHA-256 / 旧结果 SHA-256 | ✅ 已存证（见报告 `hashes`） |

命令（**本轮未执行**，也**不允许**把结果写回 `results/analysis/freegen_freegen-14bi.jsonl`）：

```bash
cd /workspace/term-sense-interp
nohup .venv/bin/python scripts/21_freegen.py \
  --model models/Qwen2.5-14B-Instruct \
  --tag freegen-14bi-missing1353-v1 \
  --dataset results/repair_20260917/dsh002/frozen/dataset_freegen-14bi-missing1353-v1.jsonl \
  --instruct --dtype bfloat16 --big \
  > results/logs/fg_14bi_missing1353_v1.log 2>&1 &
```

- 产物会写到 **`results/analysis/freegen_freegen-14bi-missing1353-v1.jsonl`**（新文件），
  并带 `.run.json` 运行指纹；老文件一行不动。
- **`--instruct` 必须加**：不加就是拿补全式 prompt 喂 chat 模型。
- 补跑完成后，**新旧结果要分开报告**：新 tag 结果身份已验证；旧 300 行标记
  `legacy_not_verified`，只作为历史对照，**不能合并成一个"1653 条"的比率**。
- 重判用 §二.2 的命令扫这个新文件。

### 🟡 2. 自由生成汇总（脚本已经有了）

```bash
.venv/bin/python scripts/22_freegen_summary.py \
  --files results/analysis/freegen_freegen-15b.jsonl \
  --out-dir results/repair_20260917/dsh002/rerun
```

CLI 已核对：脚本只有 `--files / --out-dir / --sample-source / --seed`
（`.venv/bin/python scripts/22_freegen_summary.py --help` 可验），
上例是它的真实用法，不是示意。会输出 `*.literal-v2.jsonl` +
`freegen_summary.md` + 30 条盲样本；`semantic_label` 恒为 `not_reviewed`。

> 不要再用 `--files results/analysis/freegen_*.jsonl` 一把梭：那会把 6 个文件
> （含只跑了一半的 14bi）混进同一份汇总，读起来像"六个尺度都齐全"。

### 🟡 3. 用新口径重跑整词口径的生成部分

`results/analysis/wordlevel_*.jsonl` 里的 `gen_pick` 是**旧四分类**，
`16_wordlevel.py --generate` 已改成 literal-v2，但**历史产物没有重跑**：

```bash
.venv/bin/python scripts/16_wordlevel.py \
  --model models/Qwen2.5-1.5B --tag exp224-litv2 --generate \
  --out-dir results/repair_20260917/dsh002/rerun/wordlevel
```

### 🟡 4. patching 必须用新控制设计重跑才算数

历史 `results/patching/exp224*.jsonl`（7040 行/个）用的是旧控制设计，
问题已在 DSH 002 量化（见 `notes/16` 第四节与
`results/repair_20260917/dsh002/evidence/historical_patching_control_audit.json`）：

- **控制向量长度不匹配**：`term_rand`/`term_donor` 的位移长度是 `term_src` 的
  **4–44 倍**（1.5B 上 L0：0.510 vs 21.681 / 22.618，即 **42.5×/44.4×**；
  L4：1.850 vs 51.167，即 **27.7×**）。在这种量级下，
  "+4~5 nats 的变化"无法区分"移植了这个义项"与"往残差里灌了一个大向量"。
- **末层行物理不可用**：L27 的 `usable_layer` 在 880 行上全为 `False`
  （hook 抓的是 final norm **之前**的表示，却按"已归一化"跳过 RMSNorm）。
- 旧设计**没有 self-patch 零基线**，也没有等距离随机/等距离跨术语对照。

新脚本 `scripts/04_patch_hf.py` + `_patch_controls.py` 已改成
`term_self` / `term_rand_delta` / `term_donor_delta`（位移等长）+ 破坏性 `term_zero`，
并对越界层号直接 `raise`（旧版是静默丢弃）。**历史 patching 数字不要用来谈机制。**

### ⚪ 5. 没做的（都有明确原因）

| 项 | 原因 |
|---|---|
| **框架效应 / 术语表效应的 item 方差** | 只做了语境效应（`itemvar_15b`） |
| **InternLM 跨家族** | remote code 与 `transformers` 5.17 不兼容 |
| **MiniCPM3-4B 跨家族** | 只有 chat 版，会变成"第二个 instruct 对照" —— **待裁决** |
| **候选集重建** | 约 1/3 输出在候选之外，但换候选 = 换 DV，已有结果全部不可比 |
| **候选重叠的领域裁决** | `bomb=下包点` / `plant=下包`、`tank=坦克` / `tanker=坦克位` 等，**必须人工定，本轮不擅自改 gold**（见 `notes/16` 第二节） |
| **14B patching** | 本机 48G 内存的硬限制（14B bf16 就要 28G） |
| 博客初稿 | 未开始 |

---

## 三、环境与关键约束（**接手必读**）

### 3.1 机器

- **48GB 内存**，MPS 后端，**MPS 硬上限 28.08 GiB**（`PYTORCH_MPS_HIGH_WATERMARK_RATIO` 改不动）
- 14B 用 bfloat16 就要 **28G**，所以 **14B 上生成类实验极慢且容易挂**
- 磁盘剩余约 560GB

### 3.2 跑批的硬规矩

| 规矩 | 原因（都是踩过的坑） |
|---|---|
| **每个单元后 `del` + `gc.collect()` + `torch.mps.empty_cache()`** | 不然 MPS 分配器一路涨到 28G 上限（P40） |
| **14B 必须用 `02_extract_big.py` / `21_freegen.py --big`** | 省内存模式；普通脚本直接 OOM |
| **续跑只对"有 `.run.json` 指纹"的产物生效** | 六个历史 `freegen_*` 都没有指纹 → 直接拒绝；换脚本/参数/数据也必须换新 tag |
| **补跑历史缺口要"新 tag + 新数据集"** | 见 §二.1；把新行混进老文件会让新旧身份不可分 |
| **不要用 `path.open("w")` 写中间产物** | 用 `_readout.atomic_write_jsonl` |
| **跑前先跑 `preflight_candidates`** | 查零宽 token、字节回退、两候选首 token 碰撞（P35） |
| **patching 层号必须显式指定且合法** | 新脚本越界直接报错；旧脚本静默丢层，会让人以为"这个层没效应" |

### 3.3 两种模型目录布局（P33，很容易踩）

- `models/Qwen2.5-1.5B` 是 **symlink 到 HF 缓存**，要用 `_readout.resolve_model_path()` 解析
- `models/Qwen2.5-14B-Instruct` 是**平铺**的
- 传错会报 `Couldn't instantiate the backend tokenizer ... sentencepiece or tiktoken`，
  **症状和"缺依赖/没下完"一模一样**

### 3.4 模型清单

| 模型 | 路径 | 状态 |
|---|---|---|
| Qwen2.5-0.5B / 1.5B / 7B / 14B | `models/` 或 HF 缓存 | ✅ |
| Qwen2.5-0.5B/1.5B/7B/14B-Instruct | `models/` | ✅ 14B 是 29.55G，8 分片逐字节校验通过 |
| Llama-3.2-1B | `unsloth/Llama-3.2-1B`（HF 缓存） | ✅ |
| Yi-1.5-9B | `01-ai/Yi-1.5-9B`（HF 缓存） | ✅ |
| InternLM2.5-1.8B | `internlm/internlm2_5-1_8b` | ⚠️ 加载不兼容，已放弃 |

---

## 四、文档地图

| 文档 | 看什么 |
|---|---|
| **`学习指南.md`（项目根）** | ⭐ **唯一主学习入口**：零基础一次读完；与旧文档的对应与本轮更正见 `review/学习材料整合映射.md` |
| **`notes/阶段报告/15-最终结论汇总.md`** | 能说什么/不能说什么（**顶部有 DSH 001 更正提示**） |
| **`notes/16-修复与学习指南.md`** | ⭐ 修复专题附录：三个"为什么"、待人工审核清单、什么必须重跑（**DSH 002 已逐条修正事实**） |
| `notes/00` / `notes/04` / `notes/10` / `notes/11` / `notes/12` | 历史版本 / 历史审查记录（顶部均有提示），**不代表当前结果** |
| **`review/DSH-REPORT-005.md`** | DSH 005 学习材料整合的验证报告（链接、算术、条件表、旧正文保留） |
| **`review/执行记录/DSH-REPORT-002.md`** | 本轮（DSH 002）逐条修正位置、依据、命令与退出码 |
| `review/执行记录/DSH-REPORT-001.md` | DSH 001 命令、退出码、证据路径、失败与未做项 |
| `results/analysis/cond7_final.md` | cond7 六产物终稿（**顶部有更正提示**） |
| `notes/阶段报告/13-多尺度与新增实验.md` | 多尺度全过程（第八节那条已被 cond7 修正） |
| `notes/参考资料/12-弯路台账.md` | **P1–P40 全部坑**，接手前强烈建议扫一遍 |
| `review/00-索引.md` | 审查往来索引 + 状态快照 |
| `results/void/VOID.md` | **作废产物清单，不要引用** |

---

## 五、最容易犯的五个错（都犯过）

1. **把"能说谁比谁大"当成"能说大多少"**
   同一现象换把尺子差 2–4 倍（首 token +7.18 / 整串 +3.30 / 软 +1.77）。
   **只在同一口径内比较；跨口径只报排序和同向率。**（"不报效应量"是过头的规矩——
   同口径的 nats 是可以报的，见 `notes/16` §1.2。）

2. **"完美零效应"不先怀疑是 bug**
   cond7 曾算出 `+0.00`、sd `0.00`、141 条无一例外 ——
   真相是脚本漏了一个分支，两列数据同源（P39）。
   **也不是所有零效应都是 bug**：patching 早期层 `term_src` 位移本来就小（L0 时
   `interv_dist` 只有残差范数的 3.3%），零效应可能就是真实结果——
   但那时**控制向量比干预向量大 40 倍**，这种对比说明不了任何事。

3. **拿小样本快照下结论**
   曾用"修复后头 50 条"报出 52%，累积一算是 32%（P37）。

4. **把"条件差"当成"因素贡献"**
   `cond6 − cond7` 同时改了措辞/句长/信息量，差值不能归因给"照抄"。
   **两个条件同时变，就只能报告差值，不能报告归因。**

5. **把"改好脚本"当成"历史结果已修复"**
   改代码不会让历史产物变得可信。哪些字段要新 tag 重跑、哪些能从原数据重算，
   见 `notes/16` 第四节。

---

## 六、接手后建议的第一步

```bash
cd /workspace/term-sense-interp

# 1) 先看主学习指南与结论，建立预期
less 学习指南.md
less notes/阶段报告/15-最终结论汇总.md
less notes/16-修复与学习指南.md
less review/DSH-REPORT-005.md

# 2) 跑一遍单测（45 项）、本轮门禁与只读审计，确认测量工具是好的
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python scripts/29_dsh_verify_round.py \
  --json "$PWD/results/repair_20260917/dsh002/evidence/round_verify.json"
.venv/bin/python scripts/23_dsh_audit.py

# 3) 核对"缺的到底是哪 1353 个单元"（只读，不跑模型）
.venv/bin/python scripts/27_dsh_make_missing_dataset.py \
  --tag freegen-14bi-missing1353-v1 \
  --out-dir "$PWD/results/repair_20260917/dsh002/frozen" \
  --json "$PWD/results/repair_20260917/dsh002/evidence/missing_dataset_report.json"

# 4) 补跑 14B-instruct 缺口（见 §二.1 的命令；跑之前确认 MPS 空闲）
#    **不要**用旧 tag `freegen-14bi`，它没有运行指纹，会被 _run_guard 拒绝。

# 5) 复现主结果，确认环境是通的
.venv/bin/python scripts/08_stats.py --tags exp224-05b exp224 exp224-7b exp224-14b
```


---

## Codex 实验补完执行（2026-09-17，实时状态入口）

用户已授权本地后台实际补跑，Codex直接执行，无DSH。14B-Instruct两条真实推理烟测已完成，缺失1353条正式补跑使用新tag `completion-14bi-missing1353-v1`，已于16:17完成。独立核验：新1353与旧300交集0，并集1653；旧记录仍标记legacy_not_verified。**本轮受影响指标重跑及最终验收已全部完成（15/15）**。

- 实时步骤、唯一键数、进程和日志：`results/completion/status.json`（监督进程每15秒检查）。
- 完整串行清单：`results/completion/plan.json`。每项必须以实际键覆盖及 `.run.json` 完成状态验收。
- 最终报告与来源限制：`results/completion/FINAL_REPORT.md`；逐项执行记录：`results/completion/REPORT.md`。
- 原数据与历史结果哈希：`results/completion/evidence/historical_hashes.json`。
- 后续包含受影响的候选分数、big曲线、instruct术语位、1.5B/7B的新控制patching；不重跑已有完整生成文本的标签，可离线重判。
- 不把运行中写成完成；旧300条标记 `legacy_not_verified`，与新1353条分层统计。学习文档未修改。


## 补跑后的分析衔接（2026-09-17）

已独立复算候选逐token分数及三份汇总表，15份推理来源哈希一致；见`results/completion/analysis/verification.json`。历史1.5B抽样30条已完成AI辅助非盲审阅，原样本、金标准与人工待审状态未改。学习入口已连接`results/completion/analysis/结果解读.md`。剩余是标准答案核定、独立人工语义审阅；不以本轮AI暂定分类替代人工准确率。


## 研究方向确认（2026-09-17）

用户明确专注游戏术语、语境与模型内部的可解释性研究。后续以逐层读数、激活替换及术语特异性对照为主线；候选计分与译文复核作为验证支撑。详见`notes/可解释性研究主线.md`。特别注意新版patch在答案准备位置，不能称为术语位置干预。机制分析尚未完成，不以15项工程验收替代。


## 原研究目的与新机制分析（2026-09-17）

研究目的继续使用DSH原文：“模型把游戏术语翻错时，是压根不知道这个领域义项，还是知道但没调用？”此前Codex新增的方向页已改为原文索引，README恢复直接引用原目的。

已完成新7B/14B曲线及1.5B/7B干预的只读分析，统一216词和层号口径；原始数据、推理脚本未改。报告：`results/completion/interpretability/研究目的与机制证据.md`，含4组PNG/SVG、原始数据复算、逐词配对区间和敏感性分析。当前有“答案准备位置的状态干预能影响候选偏好，且后段同词平均超过匹配对照”的证据；跨术语也有较大作用，未证明知识存储或“知道但没调用”。历史修复前“patch阴性”不是新版设计的结论。

本轮分析完成不等于原科学问题已得到二分类答案。后续最小验证见报告第7节，均明确NOT RUN；涉及可靠失败样本、多个供体/随机对照、位置分离与完整生成。独立人工语义审阅仍未完成。
