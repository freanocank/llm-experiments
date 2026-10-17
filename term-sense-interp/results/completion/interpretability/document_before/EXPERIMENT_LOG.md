# 实验档案索引（EXPERIMENT LOG）

这份文件回答一个问题：**我想知道这个实验到底是怎么做的、结论从哪来，应该看哪个文件？**

项目根目录的结构：

```
README.md       项目说明（做什么、怎么跑）
HANDOFF.md      交接文档（做到哪了、下一步做什么）
EXPERIMENT_LOG.md  ← 你正在看的这份（过程索引）
data/           数据（词表、实验单元）
scripts/        代码（每个脚本做一件事）
results/        产物（数据、日志、归档）
notes/          笔记（原理、坑、结论、教程）
review/         **审查往来原件**（问题合集 1–5 / 回答合集 1–5，+ 修复待办清单、补充与更正）
                先看 review/00-索引.md；那是过程证据的归档，状态以 notes/10、notes/11 为准
```

---

## 零、第一次看这个项目？先读这个

**`notes/历史学习/00-立刻上手导读.md`** —— 60 分钟读完，从"实验在测什么"一路讲到
"现在能说什么、不能说什么"，里面每条命令都可以直接复制运行。

---

## 一、最快看懂实验的四条路径

按你想知道的深度选一条：

| 你想知道 | 走哪条路 | 花多久 |
|---|---|---|
| **① 这个实验长什么样** | 跑 `scripts/RUN_DEMO.py` —— 它把 8 个步骤全打印出来 | 1 分钟 |
| **② 原理是什么** | 读 `notes/历史学习/04-手把手实验原理教程.md` | 20 分钟 |
| **③ 结论是什么** | 读 `notes/阶段报告/05-7B结果与跨尺度对比.md` | 10 分钟 |
| **④ 过程有多曲折** | 读 `notes/阶段报告/02-第一轮结果与坑.md` + `results/logs/` | 30 分钟 |

```bash
cd ~/Desktop/term-sense-interp
.venv/bin/python scripts/RUN_DEMO.py          # 交互式，每步按回车
.venv/bin/python scripts/RUN_DEMO.py --fast   # 不等回车
```

---

## 二、目录详解

### `scripts/` —— 按功能分组（共 40+ 个，常用的就这些）

**① 数据与条件定义**（改数据只看这一组）

| 脚本 | 作用 |
|---|---|
| `terms.py` / `terms_b/c/d/e.py` | 术语表 + 手写语境句（**改语料只改这里**） |
| `terms_clean.py` | cond7 的"干净解释"（不含候选串） |
| `terms_sent2.py` | 补充的第二批句子（item 方差用） |
| `prompts.py` | **所有条件的唯一定义处**（cond0–cond7 的槽位拼装） |
| `01_build_dataset.py` | 生成 `dataset.jsonl`（秒级，不需要模型）+ 自检 |
| `09_validate_corpus.py` | 语料校验（句式、领域提示词泄漏等） |

**② 跑模型提取**

| 脚本 | 作用 |
|---|---|
| `02_extract.py` | 1.5B（TransformerLens 版，含逐层 logit lens） |
| `02_extract_hf.py` | 原生 transformers 版（**7B / 14B 必须用这个**） |
| `02_extract_big.py` | 大模型专用（省内存、可续跑） |
| `02_extract_instruct.py` / `..._instruct_big.py` | instruct 版（套 chat template + 重标定读数位） |

**③ 分析（不需要模型，秒级）**

| 脚本 | 作用 |
|---|---|
| `05_onset_analysis.py` / `03_analyze.py` | 行为汇总（口径分列） |
| `06_patch_analysis.py` | 干预结果汇总 + 跨尺度 |
| `08_stats.py` | 统计检验（配对 t、d_z、二项、FDR、bootstrap CI） |
| `10_group_analysis.py` | 按语义漂移类型分组 |
| `11_coverage.py` | **候选覆盖率**（决定主指标是否合法） |
| `12_miss_audit.py` | 未命中样本审计（模型到底在翻译什么） |
| `13_tokenizer_health.py` | 跨家族切词体检（首 token 碎片率） |
| `14_multiscale.py` | 多尺度汇总 |
| `15_crossfamily.py` | 跨家族复现（Llama 等） |
| `16_wordlevel.py` / `17_wordlevel_summary.py` | 整词口径（回应"只读首 token"的 P32） |
| `19_cond7_analysis.py` | cond6 vs cond7 —— 量化"照抄份额" |
| `20_item_variance.py` | item 方差（回应"每词只有一句"） |
| `21_freegen.py` | 自由生成对照 |

**④ 干预与工具**

| 脚本 | 作用 |
|---|---|
| `04_patch.py` / `04_patch_hf.py` | 激活移植（1.5B / 7B+）；`archive_04_patch_v1.py` 是**已作废**的旧设计 |
| `00_download_models.py` / `00_download_modelscope.py` / `00b_fetch_resume.py` / `30_download_alt_families.py` | 下载（HF / ModelScope / 断点续传 / 其他家族） |
| `_lens.py` / `_terms_util.py` / `_readout.py` | 共享实现：logit lens、术语定位（含 `term_start/term_end`）、读数位 |
| `RUN_DEMO.py` / `demo_layers.py` | 一键体验 / 单条数据详解 |

**看代码的推荐顺序**：`prompts.py` → `terms.py` → `01_build_dataset.py` → `_readout.py` → `02_extract*.py` → `11_coverage.py`（主指标合法性）→ `08_stats.py`

### `data/` —— 输入

| 文件 | 内容 |
|---|---|
| `raw/gaming_polysemy_terms.json` | 术语挖掘结果（77 词，含语义漂移分类 + 来源链接） |
| `processed/dataset.jsonl` | **1717 个实验单元 = 224 术语 × 8 条件**（cond0–cond6 各 224，`cond7_glossary_clean` 仅 149）；这是所有实验的输入 |
| `processed/dataset_summary.json` | 生成时自检：规模、条件分布、首 token 不可用名单（8 个）、字节回退数（0） |
| `processed/versions/` | **数据集版本快照**（文件名含单元数与内容哈希），语料迭代可回溯 |

### `results/` —— 输出

```
results/
├── baseline/     各尺度各模型的提取结果（tag 见下一节）
├── patching/     干预结果（含 batches_*/ 分批落盘，可续跑）
├── analysis/     汇总：覆盖率、漏检审计、切词体检、跨家族、整词口径、多尺度统计
├── void/         **已作废产物**（旧 few-shot / A1 修复前），不要引用——原因见 void/VOID.md
├── archive/      更早的历史轮次
├── logs/         运行日志（想知道"当时发生了什么"就看这里）
├── resid/        残差流（较大，patching 用）
└── smoke/ · logit_lens/   冒烟测试与预留
```

### `notes/` —— 笔记（按阅读顺序编号）

| 文件 | 内容 |
|---|---|
| `00-立刻上手导读.md` | **第一次看先读这个**：60 分钟读懂全流程 |
| `01-文献对照与定位.md` | 与 Anthropic 情绪向量研究的关系、博客定位、引用清单（含生成行为文献） |
| `02-第一轮结果与坑.md` | 三个测量陷阱的完整记录 |
| `03-阶段性汇报.md` | 中途汇报（数字已被后续推翻，看结论请用 13） |
| `04-手把手实验原理教程.md` | 技术版原理：义项边际、logit lens、patching |
| `05-7B结果与跨尺度对比.md` | 早期两尺度对比（历史） |
| `06-因果尝试与表征行为关联.md` | patching 为什么失败 + 替代分析（**注意文中的 A1 更正**） |
| `07-数据说服力评估.md` | 早期统计检验与样本量审计（**已过时，见 13**） |
| `08-语料构建与分组结果.md` | 219 词语料构建 + 分组结果（历史） |
| `09-最终结果-219词两尺度.md` | ⚠️ 219 词数字已被 `exp224` 取代 |
| `10-原始输出探索与零基础原理.md` | **大白话版原理（不需要 AI 背景）+ 原始输出实录 + 文献对照（§9）+ 状态同步（§12）** |
| `11-审查问题核对与说明.md` | 实验方对审查问题的核对与处置 |
| `12-弯路台账.md` | **P1–P17：全部踩过的坑**，按严重度标星，含判据与修法 |
| `13-多尺度与新增实验.md` | **多尺度结果与新增实验（当前结论看这份）** |

---

## 三、结果文件命名规则

每个 tag 会生成一组文件。**行数不固定**，取决于该轮跑了几个条件：
例如 `exp224*.jsonl` = **1568 行**（7 条件 × 224），cond7 补跑后为 1717。

| 后缀 | 是什么 | 怎么用 |
|---|---|---|
| `<tag>.jsonl` | 原始提取结果，每行一个单元 | 逐条查、二次分析（主指标字段 `margin_readout`） |
| `<tag>_meta.json` | 这轮跑的参数与自检值（含 logit-lens `max|Δ|`） | 复现用 |
| `<tag>_neutral.json` / `_gain.jsonl` / `_onsetsummary.json` / `_per_term.csv` | 早期流程的裸词基线与汇总 | 只有旧 tag 才有 |

**tag 的含义**（重要，别搞混）：

| tag | 状态 | 说明 |
|---|---|---|
| `exp224` / `exp224-05b` / `exp224-7b` / `exp224-14b` | ✅ **当前有效（base）** | 224 词；0.5B/1.5B/7B/14B，各 1568 行（7 条件） |
| `exp224-{05b,15b,7b}-instruct` | ✅ **当前有效（instruct）** | 同语料 + chat template，读数位重标定 |
| `wordlevel_*` / `xfam-*` | ✅ 稳健性实验 | 整词口径 / 跨家族 |
| `exp166*` / `exp95*` / `qwen2.5-*` | 🗄 历史 | 旧语料或旧口径（含"48 词 / 288 单元"时期的产物） |
| `exp219*` | ⚫ **已作废** | 旧 few-shot 版本，已移入 `results/void/` |
| `smoke*` | 🧪 冒烟测试 | 只是验证脚本能跑，**不是结论** |

---

## 三点四、最新结论一览（2026-09-17 修复后）

> 这一节的数字来自**修复 few-shot 任务泄漏之后**的干净管线。
> 之前的数字（命中率 43%、任务泄漏 45~57%）已作废，见 `results/void/VOID.md`。
> ⚠️ **2026-09-17 追加**：下表是**首 token 口径**。整词口径（P32）已跑完 1.5B：
> 效应量与主结论**同向同排序**，但"译法−解释"gap 被首 token 口径放大（2.16 → 1.50）；
> 行为口径（贪婪生成）**修正了两条结论**，见本节末尾"整词口径"小节。

### 主结论：三组效应在**五个模型**上一致复现

| 对比 | 0.5B | 1.5B | 7B | 0.5B-inst | 1.5B-inst |
|---|---|---|---|---|---|
| 语境强度 | +3.20 | +3.16 | +5.24 | +3.30 | +5.55 |
| 纯框架 | +0.80 | +1.13 | +1.55 | +0.74 | +2.23 |
| 术语表(译法) | +5.92 | +7.18 | +7.06 | **+10.91** | **+17.24** |
| 术语表(解释) | +2.78 | +5.02 | +6.64 | +4.15 | **+13.48** |

### 三条值得单独讲的发现

1. **术语表是最强手段，且在 instruct 上强度翻倍以上**
   （+7 → +17，1.5B 尺度；偏游戏义占比 65% → **93%**）

2. **"给解释"的效力随规模急剧上升**
   0.5B 给解释只有 28% 偏游戏义，1.5B-instruct 到 **88%**。
   说明 chat 模型真的"读懂"了术语表的解释，不是照抄。

3. **语境与框架效应都随规模增强**，且在 instruct 上保留。

### 整词口径（P32，2026-09-17 新增）——**两条结论要修正**

主指标读的是"答案第一个 token"，而 Qwen2.5 词表把大量游戏词切碎
（`stagger`→`['st','agger']`），且 **base/instruct/四尺度共用同一词表**（md5 相同）。

**① 主指标没事**：整词口径（候选整串 logP 连乘）与首 token 口径在
**92.1%** 的多 token 单元上给出**同一方向**（单 token 单元 100%，n=1512）。
→ 条件间配对差值可信，**不需要推倒重来**。

**② "命中率"作废，换成贪婪生成口径**（1.5B，n=216/条件）：

| 条件 | 日常义 | 游戏义 | 未命中 |
|---|---|---|---|
| 无语境 | 45.4% | 4.6% | 50.0% |
| 日常句 | 58.8% | 2.3% | 38.9% |
| 游戏句 | 43.1% | 7.4% | 49.5% |
| **术语表(译法)** | 24.5% | **55.6%** | 19.9% |
| 日常框架 | 46.8% | 5.1% | 48.1% |
| **游戏框架** | 44.0% | **8.3%** | 47.7% |
| **术语表(解释)** | 46.8% | **43.1%** | **10.2%** |

**修正两条**：
- **"告诉模型这是游戏文本"几乎没用**（游戏义仅 8.3%，与无语境 4.6% 相当）——
  加一句"这是游戏台词"远不如给一张术语表（55.6%）。
- 上文"给解释的效力随规模上升、在 14B 上追平译法"**只在首 token 口径成立**；
  行为口径上**给译法选中游戏义的比例仍明显更高**（55.6% vs 43.1%）。
  给解释的真实优势是**任务遵守度**（未命中仅 10.2%，译法 19.9%）。

详见 `notes/阶段报告/13-多尺度与新增实验.md` 第八节（四尺度）与**第十二节（整词口径）**。

---

## 三点五、核心数字一览（每个数字对应哪个文件）

> ⚠️ **本节数字是 219 词 / `exp166` 时期的快照，已被 `exp224`（224 词、few-shot 已按任务格式修正）取代。**
> 当前权威结果见 `review/00-索引.md` 的状态段（语境 +3.16 / 纯框架 +1.13 / 术语表 +7.18）与 `notes/10` §12；
> **引用本节任何数字前，先核对对应文件是否还存在。**

**行为结果**（术语位置读数 `margin_term`，正值=偏游戏义）

**1.5B，219 词语料（n=215）** —— 文件 `results/baseline/exp166.jsonl`

| 条件 | 均值 | 偏游戏义占比 | 显著性 |
|---|---|---|---|
| 无语境 | -1.13 | 37.2% | p=0.0002 |
| 日常语境句 | -3.79 | **21.4%** | p=1e-12 |
| 游戏语境句 | -1.82 | 33.5% | p=1e-06 |
| 游戏句+术语表 | **-0.53** | **43.7%** | p=0.076 |
| 歧义句+日常框架 | -2.06 | 28.8% | p=5e-10 |
| 歧义句+游戏框架 | -1.27 | 34.0% | p=3e-06 |

**三组对比（FDR 校正后）**：语境强度 **+1.97 (d=0.50) \*\*\*** ·
纯框架 **+0.78 (d=0.45) \*\*\*** · 术语表 **+1.28 (d=0.27) \*\*\***

**按语义漂移类型分组**（详见 `notes/08`）：
narrowing +2.72\*\*\* · metonymy +2.70\*\*\* · metaphor +2.02\*\*\* ·
loan_shift +0.74 n.s. · broadening −0.02 n.s.

**7B，166 词语料（n=162）** —— 文件 `results/baseline/exp166-7b.jsonl`
术语表条件 **64.2% 偏游戏义**（全部条件里唯一超过 50%），p=0.0004。

---

## 四、信任度分级（引用数字前必看）

> ⚠️ 本节原先写于 219 词时期。**当前结论与效应量请看 §三点四 与 `notes/13`**；
> 下面这张表按"证据类型"分级，判断标准仍然适用。

| 数字 | 可信度 | 出处 |
|---|---|---|
| 三组效应的方向与效应量（语境 / 术语表 / 框架，五个模型） | 🟢 可引用 | `results/baseline/exp224*.jsonl`（含 `-instruct`）+ `results/analysis/stats_4scale.txt` |
| 候选覆盖率、未命中样本在翻译什么 | 🟢 可引用 | `results/analysis/coverage_miss_exp224.tsv`、`miss_audit_exp224.tsv` |
| 逐层 logit lens 曲线 | 🟡 相关性证据 | `margin_by_layer` 字段；**只能比形状**，各尺度起点口径不同 |
| patching（强对比，A1 已修） | 🔴 **两尺度都测不出因果**（L27 不可用） | `results/patching/*.jsonl`、`patching/summary.json` |
| 整词口径（P32：不只读首 token） | 🟡 修正了首 token 偏 | `results/analysis/wordlevel_*` |
| 跨家族复现 | 🟡 仅 Llama-3.2-1B（整词口径） | `results/analysis/wordlevel_xfam-llama32-1b.jsonl` |
| **任何"模型 X% 默认走日常义"的绝对值** | 🔴 **不要引用** | 候选词频/口径伪影，见 `notes/02`、`notes/12` P1 |
| `results/void/` 与 `archive/` 里的所有数字 | 🔴 不要引用 | 原因见 `results/void/VOID.md` |

---

## 四点五、⚠️ 已发现的问题（引用数字前必看）

**2026-09-17 更新**：1~5 条**均已确认并修复落地**（各自的残留限制写在表内）。
细节见 `notes/10` §6 / §10 / §11 / §12、`notes/12`（P1–P17 台账）、`review/00-索引.md`。

| # | 问题 | 影响范围 | 状态 |
|---|---|---|---|
| 1 | 术语定位取"第一次出现"，且返回术语**首** sub-token | 旧 1.5B 的 cond4/5 读错格（219/219） | ✅ 已修：取最后一次 + 记录 `term_start/term_end`，读数改在答案位 |
| 2 | cond1/2/3 的 prompt 不以术语结尾（**漏改**） | 末位读数不可当义项读数 | ✅ 已修：八个条件统一以「术语 + 翻译成中文是：」结尾 |
| 3 | `zh_first_char_distinct` 漏标；两种口径混进同一均值 | n 与均值对不上（215/217/−1.13/−1.16/−1.17） | ✅ 已修：flag 自动计算；排除名单 8 个（含 `life`）；有效 n = 216 |
| 4 | tag 撞车导致结果被覆盖 | 166 词版 7B 结果被覆盖 | ✅ 已修：增量写出 + 防覆盖 + 语料规模入 tag；旧产物移入 `results/void/` |
| 5 | **【致命】patching 的读数与干预落在同一位置** | 因果章节失效；"几何效应"是误诊，已撤回 | ✅ 已修（从真实输出读数）；重跑后**两尺度仍测不出因果**，**L27 标注不可用、干预力度未记录** |

**当前必须带上的限制（写博客时）**：

- `cond7` 只有 **149** 个术语 → cond6/cond7 的对比建立在**非随机子集**上，报数时要同时给子集与全量（`问题合集 7` 的要求）。
- 每个"术语 × 条件"只有 **1 句** → 只能说"在这批句子上成立"；`20_item_variance.py` 已把 item 方差量化。
- 命中率**必须拆开报**：61.8%（严格）里约 **3/4 落在日常义候选**（`review/补充2`）。

---

## 五、想追某个数字是怎么来的？照着这条链走

以"术语表效应"为例（当前口径）：

```
1. 结论出处      results/baseline/exp224.jsonl            ← 逐条原始数据（字段 margin_readout）
                 或 results/analysis/stats_4scale.txt      ← 多尺度汇总

2. 数据怎么来的  scripts/02_extract*.py                    ← 跑模型的代码
                 + data/processed/dataset.jsonl            ← 输入（prompt 原文，1717 单元）
                 + scripts/terms*.py                       ← 语料（术语与句子）
                 + scripts/prompts.py                      ← **唯一的条件定义**（cond0–cond7）
                 + scripts/_readout.py                     ← 读数位怎么算

3. 运行日志      results/logs/*.log                        ← 当时的实际输出（含 logit-lens 自校验）
4. 口径定义      scripts/11_coverage.py                     ← 命中率 / 覆盖率
                 notes/13（当前结论）、notes/12（踩过的坑）
5. 走过的弯路    review/ 全套 + results/void/VOID.md        ← 哪些数字被推翻、为什么
```

**自校验是可信度的锚点**：每个提取脚本都会拿"末层 logit lens 的结果"和"模型自己算的 logits"对比，
差值应在 1e-6~1e-2 量级（写在日志与 `_meta.json` 的 `lens_selfcheck_max_abs_diff`）。
**这个数不对，后面所有读数都不能信。**

---

## 六、想自己重跑一遍

⚠️ **先读 `review/00-索引.md` 与 `notes/12`（P1–P17）**，否则会把踩过的坑再踩一遍。

```bash
cd ~/Desktop/term-sense-interp
V=.venv/bin/python

# 1) 改完 terms*.py 后重建数据集（秒级，不需要模型；会写 dataset_summary.json 与 versions/ 快照）
$V scripts/01_build_dataset.py

# 2) 小规模验证（几十秒）
$V scripts/02_extract_hf.py --model Qwen/Qwen2.5-1.5B --limit 8 --tag 试跑

# 3) 全量提取（1.5B 可用 02_extract.py；7B/14B 必须用 02_extract_hf.py 或 02_extract_big.py）
$V scripts/02_extract_hf.py --model Qwen/Qwen2.5-1.5B --tag 我的轮次
# instruct 版：套 chat template，读数位会重标定
$V scripts/02_extract_instruct.py --model Qwen/Qwen2.5-1.5B-Instruct --tag 我的轮次-instruct

# 4) 分析（都不需要模型，秒级）
$V scripts/11_coverage.py --tag 我的轮次        # 命中率 / 覆盖率
$V scripts/14_multiscale.py --tags 我的轮次      # 多尺度汇总（加 --include-instruct 含 instruct）
$V scripts/08_stats.py --tags 我的轮次           # 统计检验

# 5) 干预（分批落盘，可续跑；A1 已修，L27 结果不可用）
$V scripts/04_patch_hf.py --model models/Qwen2.5-7B/snapshots/<hash> --tag 我的轮次
```

⚠️ **内存注意事项**（曾经因此把系统跑卡死过）：
- **重任务串行跑，绝不同时开两个**（每个都要把模型读进内存）
- 环境变量 `PYTORCH_MPS_HIGH_WATERMARK_RATIO` 不要设 0.0（=关掉内存护栏）
- 7B / 14B 必须用 `02_extract_hf.py` 或 `02_extract_big.py`（TransformerLens 加载大模型会被系统静默杀掉）
