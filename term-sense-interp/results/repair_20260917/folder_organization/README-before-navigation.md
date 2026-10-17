# term-sense-interp

多义游戏术语的义项选择机制：**英→中翻译任务上的 logit lens + activation patching**。

一句话问题：模型把一个游戏术语翻错时，是**压根不知道这个领域义项**，还是
**知道但没调用出来**？

> **⚠️ 2026-09-17 更正提示（DSH 001 加，正文保留原样）**
> 1. **"知道但没调用"不能作为结论**。本项目只有"给提示后行为是否改变"的证据；
>    旧 patching 存在测量及对照限制，不能据此判定内部是否已具备相关信息。
>    本文件下文出现的"知道但没调用"一律改读作**"提示可救"**（行为口径）。
> 2. **自由生成的旧"准确率/命中率"不能引用**：那些数是旧四分类（含子串判定），
>    会把"第三种译法"和错误答案混在一起。现行口径是**保守字面匹配**（literal-v2），
>    `needs_review` 单列、不等于错；见 `notes/16-修复与学习指南.md`。
> 3. **cond6−cond7 的"照抄比例"不能引用**：两个条件同时变了措辞/信息量，差值
>    不能归因给单一因素；见 `results/analysis/cond7_final.md` 顶部提示。
> 4. 下列历史数字均出自**修复前**的脚本与产物，要更新必须用新 tag 重跑。

---

## 0. 现在进行到哪一步了

> 📘 **学习入口（唯一主入口）**：[学习指南](/workspace/term-sense-interp/学习指南.md)（零基础，读完不必再按顺序读 00/04/10/16）
> 📖 **状态入口**：`review/00-索引.md`（审查往来索引 + 当前状态快照 + 该做什么）
> 🧭 **过程与信任度**：`EXPERIMENT_LOG.md`　📚 **历史原理文档（已标历史版本）**：`notes/10`（大白话版）、`notes/04`（技术版）
> 🎯 **核心结论与四尺度表**：`notes/13`（第九节 = 三分法；第八节 = 四尺度；第十节 = patching）
> ⚠️ `notes/07` 是早期状态；当前进度请看 `HANDOFF.md`，研究结论引用前仍须核对更正与产物。

| 步骤 | 状态 | 产物 |
|---|---|---|
| 语料 | ✅ **1717 单元 = 224 术语 × 8 条件**（cond0–cond6 各 224；`cond7_glossary_clean` 仅 149，因为它要求解释里不含任何候选串）。**八个条件在全部尺度上都已跑完** | `data/processed/dataset.jsonl` |
| 0.5B base | ✅ 1568 行，有效 n = 216 | `results/baseline/exp224-05b.jsonl` |
| 1.5B base | ✅ 1568 行 | `results/baseline/exp224.jsonl` |
| 7B base | ✅ 1568 行 | `results/baseline/exp224-7b.jsonl` |
| 14B base | ✅ 1568 行（多次续跑完成；本机 48G 内存的极限） | `results/baseline/exp224-14b.jsonl` |
| 0.5B / 1.5B / **7B** instruct | ✅ 各 1568 行（chat 模板 + 重标定读数位） | `results/baseline/exp224-{05b,15b,7b}-instruct.jsonl` |
| **14B instruct** | ✅ **1568 行 + cond7 149 行**（模型 29.55G 已下完并逐字节校验） | `results/baseline/exp224-14b-instruct.jsonl` |
| 跨家族复现 | 🟡 Llama-3.2-1B 已跑完（整词口径）；InternLM2.5 因 remote code 与新版 transformers 不兼容而搁置 | `results/analysis/wordlevel_xfam-llama32-1b.jsonl` |
| 整词口径（P32 稳健性） | ✅ 1.5B / 7B / 14B 完成 | `results/analysis/wordlevel_exp224*.jsonl` |
| **cond7 干净解释**（回应审查 X1） | ✅ base 1.5B/7B/14B + instruct 1.5B/7B/14B **六产物全完成** | `results/analysis/cond7_final.md` |
| **自由生成四分类**（回应"卷子过窄"） | ✅ 0.5B/1.5B/7B/14B base 各 1653 行；instruct **1.5B 1653 行**、14B 仅 300/1653（缺 1353，见 `HANDOFF.md` 与 DSH 001 审计） | `results/analysis/freegen_*.jsonl` |
| **item 方差**（回应"每词一句"） | ✅ 81 词 × 2 句 | `results/analysis/item_variance_audit.md` |
| 未命中三分类（回应"框架是否过窄"） | ✅ 528 条已归类 | `results/analysis/miss_507_audit.md` |
| patching（强对比） | ✅ 1.5B / 7B 各 7040 行；**两尺度都测不出因果**（L27 标注不可用） | `results/patching/`、`results/patching/summary.json` |
| 统计汇总 | ✅ 四尺度同一脚本输出 | `results/analysis/stats_4scale.txt` |
| 博客初稿 | ⬜ 未开始 | — |

**四个当前数字**（出处：`results/analysis/stats_4scale.txt`，n=216，同表同 n）：

| 效应 | 0.5B | 1.5B | 7B | 14B |
|---|---|---|---|---|
| 语境强度（日常句→游戏句） | +3.20 | +3.16 | **+5.24** | +4.62 |
| 纯框架（歧义句换框架） | +0.80 | +1.13 | +1.55 | +0.96 |
| 术语表（给译法） | +5.92 | +7.18 | +7.06 | **+8.65** |
| 术语表（给解释） | +2.78 | +5.02 | +6.64 | **+8.69** |
| **译法 − 解释** | **+3.14** | +2.16 | +0.42 | **−0.04** |

**整词口径复核（P32）**：上表是**首 token 口径**；整词口径（候选整串 logP）在
1.5B / 7B 上给出**同向、同排序、同量级**的效应，两口径在 **92–94%** 的单元上方向一致
→ **主指标站得住**。唯一系统性差异：**"译法−解释"gap 被首 token 口径放大**
（1.5B 2.16 → 1.50；7B 0.42 → 0.33），**这个 gap 必须两口径并列报**。
详见 `notes/13` 第十二节。

**行为口径（贪婪生成，1.5B / 7B）**——旧"命中率"指标作废，改用这个：

> ⚠️ **这张表是修复前产物的旧口径**（四分类 + 子串/前缀判定，偏宽）。
> 现行口径是 `_evaluation.classify_literal`（保守字面匹配，literal-v2），
> 已重判的产物在 `results/repair_20260917/*.literal-v2.jsonl`；
> 但**历史运行身份未经验证**，这些数字只能当"方向性参考"，不能用新口径重新宣称。

| 条件 | 1.5B 游戏义 | 7B 游戏义 |
|---|---|---|
| 无语境 | 4.6% | 2.3% |
| 日常句 | 2.3% | 1.4% |
| 游戏句 | 7.4% | 8.8% |
| 术语表(译法) | **55.6%** | 51.9% |
| 游戏框架 | 8.3% | 11.1% |
| 术语表(解释) | 43.1% | **59.7%** |

两条由此确定的结论：
1. **"告诉模型这是游戏文本"几乎没用**（8–11%，与无语境 2–5% 一个量级），
   而术语表是 52–60% → **加一句框架说明远不如给一张术语表**。
2. **给"解释"的效力随规模上升并反超给"译法"**（1.5B 落后 12.5pp → 7B 领先 7.8pp）。
   这是**行为证据**，比首 token 版本强。

全部 p < 0.001（BH-FDR 校正后），除 7B 的"译法−解释"（p=0.054）与 14B 的（p=0.85）。

**⭐ 本轮最核心的一张表**（`notes/13` 第九节）：把每个术语按"无提示选谁 / 给了答案选谁"分三类——

> ⚠️ **表格标题与列名有越界表述**。表算的是"无提示时没选游戏义、给术语表后选了"的行为变化，
> 只能叫**「提示可救」**，不能叫**「知道但没调用」**（后者是能力判断，需要机制证据，
> 而本项目 patching 阴性）。下表数字本身未重算。

| 尺度 | 不知道 | **知道但没调用** | 本来就选对 | 知道但没调用占比 |
|---|---|---|---|---|
| 0.5B | 74 | 96 | 46 | **56.5%** |
| 1.5B | 64 | 114 | 38 | **64.0%** |
| 7B | 52 | 125 | 39 | **70.6%** |
| 14B | 35 | 143 | 38 | **80.3%** |

→ 行为层面能说的是：**"给提示能救回大部分错误，且这个比例随规模上升"（14B 达 80.3%）**。
不能说的是"模型内部本来就知道"。

> **口径提醒**：① 上表是**行为证据**，能证明"义项可被取出"，**不能**证明"中间层已算出游戏义"；
> 要给机制证据需 logit lens / patching，而本项目 patching **测不出因果**，别越界写。
> ② 命中率必须**严格 / 宽松 / 来源拆分三个数同表同 n**一起报（50% 只是两个自撰候选串的中点，
> 是仪器属性不是模型属性）；口径见 `review/历史审查/补充2-命中率指标-给主Agent.md`。
> ③ **绝对数字不可跨 prompt 格式相减**：instruct 用了 chat 模板且读数位重标定，
> 只能比模式（方向、排序），见 `notes/13` 第三节。

**⚠️ 作废产物**：`results/void/` 下的文件（`exp219*` 的旧 few-shot 版本、A1 修复前的 patching）**不要引用**，
原因与替代文件见 `results/void/VOID.md`。数据集已有版本化备份：`data/processed/versions/`（文件名含规模与内容哈希）。

## 1. 目录结构

```
term-sense-interp/
├── scripts/
│   ├── 00_download_models.py   # 下模型（可反复跑，断点续传）
│   ├── terms.py                # 术语词表 + 手写语境句（改数据只改这里）
│   ├── prompts.py              # prompt 模板与四种条件定义
│   ├── 01_build_dataset.py     # 生成 dataset.jsonl（秒级，不需要模型）
│   ├── 02_extract.py           # 前向 + 义项边际 + logit lens + 存残差
│   ├── 03_analyze.py           # 汇总核心数字，出 CSV/JSON
│   └── _debug_lens.py          # 排查 logit lens 形状问题用的小脚本
├── data/
│   ├── raw/gaming_polysemy_terms.json   # 术语挖掘结果（77 词，含语义漂移分类）
│   └── processed/dataset.jsonl          # 实验单元（本项目的核心数据）
├── results/
│   ├── baseline/<tag>.jsonl             # 每个单元的边际与逐层曲线
│   ├── resid/<tag>.pt                   # 残差流（patching 用）
│   └── download.log / extract_*.log
├── notes/
│   └── 01-文献对照与定位.md              # 与 Anthropic 情绪向量研究的关系、博客定位
└── review/                              # 审查往来原件（问题/回答合集 1–5、修复待办清单、补充与更正）
    └── 00-索引.md                       # **先看这个**：按轮次索引 + 当前状态快照 + 该做什么
```

---

## 2. 实验设计（为什么这么设计）

### 2.1 四个条件

| 条件 | prompt 里有什么 | 它回答什么 |
|---|---|---|
| `cond0_noctx` | 只有英文术语 | 模型**默认**走哪个义项（训练语料的先验） |
| `cond1_default` | 日常语境句 | 语境与默认一致时的读数（下界/对照） |
| `cond2_gaming` | 游戏语境句 | **关键条件**：语境要求它启用领域义项 |
| `cond3_glossary` | 游戏句 + 术语表注入 | 知识冲突：外部知识与参数记忆打架 |

`cond1` 与 `cond2` 是**真正的最小对比**：只换语境句，其余完全一致。
`cond2` 与 `cond3` 回答的是本地化工程里最实际的问题——**术语表到底能不能救回义项**。

### 2.2 义项边际（sense margin）

正值 = 偏游戏义，负值 = 偏日常义。三个口径，互相校验：

| 口径 | 算法 | 用途 |
|---|---|---|
| `margin_first_soft` | 候选中文串首 token 的 log-prob 差 | 主读数，跟 logit lens 的硬读数同源 |
| `margin_seq_norm` | 整个中文候选串的 log-prob 差 ÷ token 数 | 避免"长译文吃亏"的长度偏置 |
| 层曲线硬读数 | 每层残差经 lens 投影后，两个首字符的 logit 差 | 定位"义项在第几层被决定" |

⚠️ 两个术语（`burst` 爆裂/爆发、`flash` 闪光灯/闪光弹）两个义项**中文首字相同**，
首 token 口径对它们无效，只能看整串口径——`03_analyze.py` 会单独标注。

### 2.3 三类行为模式（博客的核心结论结构）

对每个术语比较四个条件的边际，分成：

1. **无语境偏日常义** —— 认知语言学里"借用词的原义是先验"的机器版本；
2. **日常句偏日常、游戏句翻转** —— 语境成功调用领域义项，正常路径；
3. **游戏句仍不走游戏义** —— 真正的失败样本，再用 `cond3` 分流：
   - 术语表救得回来 → **提示可救**（旧稿写作"知道但没调用"，超证据，见顶部提示）
   - 术语表也救不回来 → **提示也救不了**（本地化对策：微调）

第 3 类就是博客标题里的那个问题。**注意**：要下"内部知道"的结论，
光靠行为不够，必须再叠一层机制证据——即中层 logit lens 里游戏义**是否曾经出现过**，
并且要有干预实验支持。本项目 patching 阴性，所以**这个结论没有建立**；
`margin_by_layer` 只能作为描述性曲线，不能当"模型知道"的证据。

---

## 3. 怎么跑（一步一步）

```bash
cd ~/Desktop/term-sense-interp
V=.venv/bin/python

# 1) 改词表 / 语境句就改 scripts/terms.py，然后重建数据集（秒级）
$V scripts/terms.py                 # 词表自检
$V scripts/01_build_dataset.py      # 生成 data/processed/dataset.jsonl

# 2) 下模型（可反复执行，断了就再跑一次）
$V scripts/00_download_models.py Qwen/Qwen2.5-7B

# 3) 跑主实验（先在 1.5B 上验证，再上 7B）
$V scripts/02_extract.py --model Qwen/Qwen2.5-1.5B --tag qwen2.5-1.5b
$V scripts/02_extract.py --model Qwen/Qwen2.5-7B  --tag qwen2.5-7b \
      --save-resid --resid-layers 0,4,8,12,16,20,24,27

# 4) 出数字
$V scripts/03_analyze.py --tag qwen2.5-1.5b
```

### 命令行速查

| 参数 | 说明 |
|---|---|
| `--model` | HF repo id 或本地路径 |
| `--tag` | 输出文件名，建议 `qwen2.5-7b` 这种 |
| `--limit N` | 只跑前 N 条，调试用（先 `--limit 4` 验证） |
| `--dtype` | `float32`（默认，MPS 更稳）/ `bfloat16`（省内存） |
| `--save-resid` | 存残差流，做 patching 必需 |
| `--resid-layers` | 存哪些层，逗号分隔；7B 建议只存 8 层以省磁盘 |
| `--no-fewshot` | 生成数据集时去掉 few-shot（消融实验用） |

---

## 4. 踩过的坑（换机器/换模型前先看）

1. **`hf` CLI 在本机会静默卡死**，退出码还是 0，看起来"下载成功"其实什么都没下。
   改用 `scripts/00_download_models.py`（走 `huggingface_hub.snapshot_download`）。
2. **本机网络：直连 HF 约 0.3 MB/s，走 127.0.0.1:7890 代理约 1.1 MB/s**，
   hf-mirror 约 0.5 MB/s。所以脚本默认走代理。
3. **TransformerLens 的 `run_with_cache` 之后必须 `reset_hooks()`**，
   否则 hook 会残留到下一次前向，把 cache 写坏（表现为张量形状莫名其妙）。
4. **MPS 上对 `(1, d_model)` 调 `model.unembed()` 会偶发返回降维结果**
   （`(1, 151936)` 被当成 2 维，再 `[0,0]` 就变标量）。
   所以 `make_lens()` 把 ln_final + unembed 剥出来，在 CPU + float32 上手算。
5. **这个 TransformerLens 版本里 Qwen 的 `ln_final` 是 `RMSNormPre`**：
   `fold_ln=True` 时 scale 已经折进 `W_U`，它只剩"除以 RMS"一步，**没有 w/b**。
   正确公式是 `rms_only(x) → unembed(x)`。`02_extract.py` 开头有硬自校验，
   拿末层 lens 结果和模型真实 logits 对齐（当前 max|Δ| ≈ 7e-6），公式错了会立刻报错。
6. **Python 3.14 装不上这套工具链**（系统默认版本），必须用 `.venv`（3.12）。
7. **术语定位不能取"第一次出现"**：`_terms_util.find_term_index` 返回第一个匹配，
   而 cond4/cond5 的 prompt 里术语在句中与末尾各出现一次 → 1.5B 那轮 **cond4/5 全部
   219/219 读在句内**（7B 的 `find_term_index_hf` 取最后一次，是对的）。
   证据与修法见 `notes/10` 第 6 节。

---

## 5. 研究诚信提醒

- 本项目的术语表与语境句**全部是公开来源 + 自己手写**，未使用公司项目的
  140 条术语 QA 数据或任何客户数据。`data/raw/gaming_polysemy_terms.json` 的来源
  链接记在文件 `_meta.sources` 里。
- 实验用的模型是公开权重，结果可复现（同一 tag 重跑会覆盖旧结果，注意备份）。
