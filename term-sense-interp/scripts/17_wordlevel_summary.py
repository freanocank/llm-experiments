#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""整词口径汇总：把 `16_wordlevel.py` 的逐单元产物压成可写进正文的表。

## 为什么需要它（P32 的第二半）

`16_wordlevel.py` 的贪婪生成结果里，`gen` 字段常常是**多行**：

    '诱饵\\nThe kettle is'     ← 模型答完答案还顺手把上下文句子补完
    '打胜\\nThe kettle is'
    'ace\\nHe aced the'

如果按"整串是否等于候选"判命中，这些**全部被判成未命中**，
于是未命中率虚高、模型能力被严重低估。正确的读法是：

1. **只取第一行**（答案是第一行，后面都是模型自作多情）；
2. 再做**四类判读**：
   - `exact`：第一行 == 候选之一
   - `prefix`：第一行是候选的**首字前缀**（模型只吐了第一个字，或吐了半个词）
   - `ext`：候选是第一行的前缀（模型多吐了字）
   - `miss`：两边都不沾

本脚本同时给出**首 token 口径 / 整词 logP 口径 / 生成口径**三列，
用来回答"主指标 `margin_readout` 到底受不受首 token 碎片伪影影响"。

用法：
    .venv/bin/python scripts/17_wordlevel_summary.py                       # 自动找全部
    .venv/bin/python scripts/17_wordlevel_summary.py exp224 exp224-7b
    .venv/bin/python scripts/17_wordlevel_summary.py --csv out.tsv
"""

from __future__ import annotations

import argparse
import json
import statistics as st
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ANA = ROOT / "results" / "analysis"
DATASET = ROOT / "data" / "processed" / "dataset.jsonl"
EXCLUDE = {"burst", "push", "flash", "skip", "tempo", "drop", "lock", "life"}
CONDS = ["cond0_noctx", "cond1_default", "cond2_gaming", "cond3_glossary",
         "cond4_frame_everyday", "cond5_frame_gaming", "cond6_glossary_explain"]
LBL = {"cond0_noctx": "无语境", "cond1_default": "日常句", "cond2_gaming": "游戏句",
       "cond3_glossary": "术语表(译法)", "cond4_frame_everyday": "日常框架",
       "cond5_frame_gaming": "游戏框架", "cond6_glossary_explain": "术语表(解释)"}
DISPLAY = {"exp224-05b": "0.5B", "exp224": "1.5B", "exp224-7b": "7B", "exp224-14b": "14B",
           "exp224-05b-instruct": "0.5B-inst", "exp224-15b-instruct": "1.5B-inst",
           "exp224-7b-instruct": "7B-inst", "exp224-14b-instruct": "14B-inst"}


def first_line(s: str) -> str:
    return (s or "").strip().split("\n")[0].strip()


def char_overlap(a: str, b: str) -> float:
    """Jaccard 字符重叠（只比汉字，忽略标点/空白）。"""
    za = {c for c in (a or "") if "\u4e00" <= c <= "\u9fff"}
    zb = {c for c in (b or "") if "\u4e00" <= c <= "\u9fff"}
    if not za or not zb:
        return 0.0
    return len(za & zb) / len(za | zb)


def judge(gen: str, ce: str, cg: str, near: float = 0.5) -> str:
    """返回 'everyday' / 'gaming' / 'ambiguous' / 'near' / 'miss' / 'empty'。

    判读顺序（从强到弱）：完全相同 → 前缀 → 一端包含另一端 → **字符重叠 ≥ `near`**。
    最后那条是为跨家族模型加的：Llama-3.2 会把「仇恨值」答成「仇恨」、
    把「一人团灭」答成「全胜」，字面不同但**明显在游戏义那一侧**；
    只按前缀判会被算成 miss，系统性低估所有模型。
    「近义」档单独计数、**不混进 gaming/everyday**，避免把弱证据当强证据。
    """
    t = first_line(gen)
    if not t:
        return "empty"
    if t == ce:
        return "everyday"
    if t == cg:
        return "gaming"
    pe, pg = ce.startswith(t), cg.startswith(t)
    if pe and not pg:
        return "everyday"
    if pg and not pe:
        return "gaming"
    if pe and pg:
        return "ambiguous"
    if t.startswith(ce) or ce.startswith(t):
        return "everyday"
    if t.startswith(cg) or cg.startswith(t):
        return "gaming"
    oe, og = char_overlap(t, ce), char_overlap(t, cg)
    if max(oe, og) >= near:
        return "near_gaming" if og > oe else "near_everyday"
    return "miss"


def load_cands():
    d = {}
    for line in DATASET.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        d[(r["term"], r["condition"])] = (r["cand_everyday"], r["cand_gaming"])
    return d


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("tags", nargs="*", default=[])
    ap.add_argument("--csv", default="")
    ap.add_argument("--in-dir", default=str(ANA),
                    help="去哪找 wordlevel_<tag>.jsonl（默认 results/analysis；烟测产物在别处时用这个）")
    args = ap.parse_args()

    src_dir = Path(args.in_dir)
    tags = args.tags or sorted(p.stem.replace("wordlevel_", "")
                               for p in src_dir.glob("wordlevel_*.jsonl"))
    cands = load_cands()
    out_rows = []

    for tag in tags:
        p = src_dir / f"wordlevel_{tag}.jsonl"
        if not p.exists():
            print(f"[跳过] {p.name} 不存在")
            continue
        rows = []
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            if r["term"] in EXCLUDE:
                continue
            if "cand_everyday" not in r:
                key = (r["term"], r["condition"])
                if key not in cands:
                    continue
                r["cand_everyday"], r["cand_gaming"] = cands[key]
            rows.append(r)
        if not rows:
            continue
        name = DISPLAY.get(tag, tag)
        n = len(rows)

        print(f"\n{'='*84}")
        print(f"整词口径汇总：【{name}】({tag})  n={n}")
        print(f"{'='*84}")

        # ---------- 表 1：三种读数口径的"偏游戏义占比" ----------
        print(f"\n【表 1】偏游戏义占比（三口径对照；差 = 整词 − 首token）")
        print(f"{'条件':<22}{'n':>5}{'首token':>10}{'整词(归一)':>12}{'整词(未归一)':>13}{'差':>8}")
        for c in CONDS:
            v = [r for r in rows if r["condition"] == c]
            if not v:
                continue
            k = len(v)
            f1 = sum(1 for r in v if (r.get("margin_readout_first") or 0) > 0) / k
            f2 = sum(1 for r in v if (r.get("margin_word") or 0) > 0) / k
            f3 = sum(1 for r in v if (r.get("margin_word_raw") or 0) > 0) / k
            print(f"{LBL[c]:<22}{k:>5}{f1:>10.1%}{f2:>12.1%}{f3:>13.1%}{f2-f1:>+8.1%}")

        # ---------- 表 2：生成口径的四类判读 ----------
        gen_rows = [r for r in rows if "gen" in r]
        if gen_rows:
            # 2a) 新产物（16_wordlevel.py --generate 修好后）自带 literal-v2 字段，
            #     这是**保守字面判定**：只有首行归一化后与候选完全相等才算命中。
            lit_rows = [r for r in gen_rows if "literal_label" in r]
            if lit_rows:
                print(f"\n【表 2a】literal-v2 保守字面匹配（新口径，不是翻译准确率）n={len(lit_rows)}")
                print(f"{'条件':<22}{'n':>5}{'游戏候选':>10}{'日常候选':>10}{'两候选相同':>12}"
                      f"{'待复核':>9}{'无中文':>8}")
                for c in CONDS:
                    v = [r for r in lit_rows if r["condition"] == c]
                    if not v:
                        continue
                    k = len(v)

                    def _cnt(label, vv=v):
                        return sum(1 for r in vv if r.get("literal_label") == label)
                    print(f"{LBL[c]:<22}{k:>5}{_cnt('exact_gaming_candidate')/k:>10.1%}"
                          f"{_cnt('exact_everyday_candidate')/k:>10.1%}"
                          f"{_cnt('ambiguous_candidates')/k:>12.1%}"
                          f"{_cnt('needs_review')/k:>9.1%}{_cnt('no_chinese')/k:>8.1%}")
                print("  「待复核」里的近义译法与错误答案都还没被语义判定，不能当命中率用。")
            # 2b) 旧临时启发式（前缀 / 包含 / 字符重叠）。它**偏宽**，
            #     是历史 kb 里那些数字的来源；新旧产物对比时不要混用。
            print(f"\n【表 2b】旧临时启发式（偏宽，仅供历史产物对照）n={len(gen_rows)}")
            print(f"{'条件':<22}{'n':>5}{'日常义':>9}{'游戏义':>9}{'近义(游戏)':>11}"
                  f"{'近义(日常)':>11}{'模糊':>7}{'未命中':>8}")
            from collections import Counter
            for c in CONDS:
                v = [r for r in gen_rows if r["condition"] == c]
                if not v:
                    continue
                k = len(v)
                cc = Counter(judge(r["gen"], r["cand_everyday"], r["cand_gaming"]) for r in v)
                miss = cc["miss"] + cc["empty"]
                print(f"{LBL[c]:<22}{k:>5}{cc['everyday']/k:>9.1%}{cc['gaming']/k:>9.1%}"
                      f"{cc['near_gaming']/k:>11.1%}{cc['near_everyday']/k:>11.1%}"
                      f"{cc['ambiguous']/k:>7.1%}{miss/k:>8.1%}")
            # 合并"强 + 近"两档，给一个稳健的上下界
            print(f"\n  合并口径（强 = 完全相同/前缀/包含；宽 = 再加字符重叠）：")
            print(f"  {'条件':<22}{'n':>5}{'日常义 强':>10}{'日常义 宽':>10}{'游戏义 强':>10}{'游戏义 宽':>10}")
            for c in CONDS:
                v = [r for r in gen_rows if r["condition"] == c]
                if not v:
                    continue
                k = len(v)
                cc = Counter(judge(r["gen"], r["cand_everyday"], r["cand_gaming"]) for r in v)
                e_s = cc["everyday"] / k
                g_s = cc["gaming"] / k
                e_w = (cc["everyday"] + cc["near_everyday"]) / k
                g_w = (cc["gaming"] + cc["near_gaming"]) / k
                print(f"  {LBL[c]:<22}{k:>5}{e_s:>10.1%}{e_w:>10.1%}{g_s:>10.1%}{g_w:>10.1%}")

        # ---------- 表 3：多 token vs 单 token 候选（伪影强度） ----------
        multi = [r for r in rows if (r.get("n_tok_everyday") or 1) > 1 or (r.get("n_tok_gaming") or 1) > 1]
        single = [r for r in rows if (r.get("n_tok_everyday") or 1) == 1 and (r.get("n_tok_gaming") or 1) == 1]
        print(f"\n【表 3】首 token 碎片伪影强度（按候选是否多 token 分组）")
        print(f"{'分组':<28}{'n':>6}{'首token':>10}{'整词(归一)':>12}{'一致率':>9}")
        for lbl, grp in (("候选含多 token（伪影重）", multi), ("候选都是单 token（伪影轻）", single)):
            if not grp:
                continue
            k = len(grp)
            a = sum(1 for r in grp if (r.get("margin_readout_first") or 0) > 0)
            b = sum(1 for r in grp if (r.get("margin_word") or 0) > 0)
            same = sum(1 for r in grp
                       if ((r.get("margin_readout_first") or 0) > 0) == ((r.get("margin_word") or 0) > 0))
            print(f"{lbl:<28}{k:>6}{a/k:>10.1%}{b/k:>12.1%}{same/k:>9.1%}")
        if multi and single:
            dm = (sum(1 for r in multi if (r.get("margin_word") or 0) > 0) / len(multi)
                  - sum(1 for r in multi if (r.get("margin_readout_first") or 0) > 0) / len(multi))
            ds = (sum(1 for r in single if (r.get("margin_word") or 0) > 0) / len(single)
                  - sum(1 for r in single if (r.get("margin_readout_first") or 0) > 0) / len(single))
            print(f"\n  → 多 token 组的口径差 {dm:+.1%}，单 token 组 {ds:+.1%}；"
                  f"{'两者接近，首 token 伪影未系统性偏移主指标' if abs(dm-ds) < 0.10 else '⚠️ 两组口径差不同，主指标可能被伪影偏移'}")

        # ---------- 表 4：整词口径的三组效应（与主表可比） ----------
        print(f"\n【表 4】整词口径的三组关键对比（配对差值）")
        per = defaultdict(dict)
        for r in rows:
            if r.get("margin_word") is not None:
                per[r["term"]][r["condition"]] = r["margin_word"]
        pairs = [("语境强度", "cond1_default", "cond2_gaming"),
                 ("纯框架", "cond4_frame_everyday", "cond5_frame_gaming"),
                 ("术语表(译法)", "cond2_gaming", "cond3_glossary"),
                 ("术语表(解释)", "cond2_gaming", "cond6_glossary_explain"),
                 ("译法−解释", "cond6_glossary_explain", "cond3_glossary")]
        for nm, ca, cb in pairs:
            d = [v[cb] - v[ca] for v in per.values() if ca in v and cb in v]
            if len(d) < 3:
                continue
            print(f"  {nm:<16}{st.mean(d):>+8.2f}   n={len(d)}   sd={st.pstdev(d):>6.2f}")

        for c in CONDS:
            v = [r for r in rows if r["condition"] == c]
            if not v:
                continue
            out_rows.append(dict(tag=tag, model=name, condition=c, n=len(v),
                                 first=sum(1 for r in v if (r.get("margin_readout_first") or 0) > 0) / len(v),
                                 word=sum(1 for r in v if (r.get("margin_word") or 0) > 0) / len(v),
                                 word_raw=sum(1 for r in v if (r.get("margin_word_raw") or 0) > 0) / len(v)))

    if args.csv and out_rows:
        import csv
        with open(args.csv, "w", encoding="utf-8", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()), delimiter="\t")
            wr.writeheader()
            wr.writerows(out_rows)
        print(f"\n写出 {args.csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
