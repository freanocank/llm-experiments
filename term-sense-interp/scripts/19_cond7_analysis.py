#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""cond7（干净解释）对比分析 —— 回答审查问题合集 6 的 X1 与 X2。

## 它回答什么

`cond6_glossary_explain` 的解释里**两个候选串都逐字出现**
（`游戏术语，一人团灭的意思，与日常的「王牌」不同`），
所以它无法区分"模型读懂了描述后自己推出该用哪个词"与"字面提示/照抄式利用输入"。
`cond7_glossary_clean` 用**不含任何候选串**的描述替代（有建库硬门槛保证）。

> ⚠️ 两个条件**不止差"候选串在不在"**：措辞、信息量、句长同时变了。
> 所以 `cond6 − cond7` **不能归因给单一因素**，更不是"照抄比例"。
> 这是条件间对比，不是把效应拆成可加成分。

于是可以算三件事：

1. **cond7 是否仍有增益**：`cond7 − cond2`（对照 `cond3 − cond2`、`cond6 − cond2`）
2. **"译法 − 解释"的 gap 在干净版上是否仍存在**（X2 的判据：> 2 则不得写"写解释就够了"）
3. **只用两条件对比**：把 cond7 与同语料同术语子集上的 cond2/cond3 比，
   这样 n 一致、可与已有的 cond6 直接对照

## 关键设计：**子集对齐**

cond7 只覆盖 149/224 个术语。要把它和 cond6 比，必须**限制在同一批术语上**，
否则"术语构成不同"会和"条件不同"混在一起。本脚本默认取三者都有值的交集。

用法：
    .venv/bin/python scripts/19_cond7_analysis.py --tag exp224
    .venv/bin/python scripts/19_cond7_analysis.py --tag exp224 --json out.json
"""

from __future__ import annotations

import argparse
import json
import statistics as st
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "results" / "baseline"
EXCLUDE = {"burst", "push", "flash", "skip", "tempo", "drop", "lock", "life"}

LBL = {
    "cond2_gaming": "游戏句（基线）",
    "cond3_glossary": "术语表(译法)",
    "cond6_glossary_explain": "术语表(解释·含候选)",
    "cond7_glossary_clean": "术语表(解释·干净)",
}


def bootstrap_ci(vals: list[float], n_boot: int = 4000, seed: int = 0) -> tuple[float, float]:
    import random
    if len(vals) < 3:
        return (float("nan"), float("nan"))
    rnd = random.Random(seed)
    n = len(vals)
    ms = sorted(sum(vals[rnd.randrange(n)] for _ in range(n)) / n for _ in range(n_boot))
    return ms[int(0.025 * n_boot)], ms[int(0.975 * n_boot) - 1]


def load(tag: str) -> dict[str, dict[str, float]]:
    p = BASE / f"{tag}.jsonl"
    if not p.exists():
        return {}
    per: dict[str, dict[str, float]] = {}
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if r["term"] in EXCLUDE or r.get("margin_readout") is None:
            continue
        per.setdefault(r["term"], {})[r["condition"]] = r["margin_readout"]
    return per


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="exp224", help="含 cond7 的产物 tag")
    ap.add_argument("--main-tag", default="", help="提供 cond2/cond3/cond6 的主产物 tag（默认同一 tag；分离文件必须显式指定并核对身份）")
    ap.add_argument("--json", default="")
    args = ap.parse_args()

    cond7 = load(args.tag)
    if not cond7:
        print(f"❌ {args.tag} 不存在或没有 cond7 数据")
        return 1
    # 主产物：cond7 实验通常只跑一个新条件，基线条件从主产物取
    main_tag = args.main_tag or args.tag
    main = load(main_tag) if main_tag != args.tag else cond7

    if main_tag != args.tag:
        differences = [(t, c) for t in cond7 if t in main
                       for c in ("cond2_gaming", "cond3_glossary", "cond6_glossary_explain")
                       if c in cond7[t] and c in main[t] and abs(cond7[t][c] - main[t][c]) > 1e-6]
        if differences:
            raise ValueError(f"基线与 cond7 产物的重叠读数不一致（{len(differences)} 条）。请先核对运行身份，或使用同一产物。")
    terms7 = {t for t, v in cond7.items() if "cond7_glossary_clean" in v}
    print(f"== cond7 分析 ==  cond7 产物：{args.tag}（{len(terms7)} 个术语）"
          f" | 基线条件来自：{main_tag}")

    # ---------- 1) 条件均值（cond7 子集上）----------
    def mean_on(per, cond, subset):
        v = [per[t][cond] for t in subset if t in per and cond in per[t]]
        return (st.mean(v), len(v)) if v else (float("nan"), 0)

    subset = [t for t in sorted(terms7) if t in main
              and all(c in main[t] for c in ("cond2_gaming", "cond3_glossary", "cond6_glossary_explain"))]
    if not subset:
        raise ValueError("没有同一术语的 cond2/3/6/7 完整交集，不能相减。")
    print(f"\n【表 1】各条件均值（限 cond7∩主产物 的 {len(subset)} 个术语；正 = 偏游戏义）")
    print(f"{'条件':<26}{'均值':>9}{'n':>6}")
    for cond in ("cond2_gaming", "cond3_glossary", "cond6_glossary_explain"):
        m, n = mean_on(main, cond, subset)
        print(f"  {LBL[cond]:<24}{m:>+9.2f}{n:>6}")
    m7, n7 = mean_on(cond7, "cond7_glossary_clean", subset)
    print(f"  {LBL['cond7_glossary_clean']:<24}{m7:>+9.2f}{n7:>6}")

    # ---------- 2) 三组增益 + gap ----------
    print(f"\n【表 2】增益与 gap（配对差值，n={len(subset)}）")
    print(f"{'对比':<30}{'差值':>9}{'95% CI':>20}{'d_z':>7}")

    def paired(a_per, a_cond, b_per, b_cond):
        d = [b_per[t][b_cond] - a_per[t][a_cond] for t in subset
             if t in a_per and t in b_per and a_cond in a_per[t] and b_cond in b_per[t]]
        if len(d) < 3:
            return None
        lo, hi = bootstrap_ci(d)
        sd = st.stdev(d)
        return st.mean(d), (lo, hi), (st.mean(d) / sd if sd else float("nan")), len(d)

    # cond7 产物里**只有 cond7 这一个条件**（它是单独跑的一个条件），
    # 所以基线一律从 main 取：paired(main[cond2], cond7[cond7])
    rows = [
        ("术语表(译法) 增益", main, "cond2_gaming", main, "cond3_glossary"),
        ("术语表(解释·含候选) 增益", main, "cond2_gaming", main, "cond6_glossary_explain"),
        ("术语表(解释·干净) 增益", main, "cond2_gaming", cond7, "cond7_glossary_clean"),
    ]
    res = {}
    for name, ap_, ac, bp_, bc in rows:
        r = paired(ap_, ac, bp_, bc)
        if r is None:
            print(f"  {name:<28}{'数据不足':>9}")
            continue
        mean, (lo, hi), dz, n = r
        res[name] = mean
        print(f"  {name:<28}{mean:>+9.2f}   [{lo:+.2f}, {hi:+.2f}]{dz:>7.2f}")

    # gap = 译法增益 − 干净解释增益
    g3 = res.get("术语表(译法) 增益")
    g6 = res.get("术语表(解释·含候选) 增益")
    g7 = res.get("术语表(解释·干净) 增益")
    print("\n【表 3】同一子集的提示条件差值（不是照抄比例或推理能力）")
    if g3 is not None and g7 is not None:
        print(f"译法 − 无完整候选说明 = {g3 - g7:+.2f}")
    if g6 is not None and g7 is not None:
        print(f"含候选说明 − 无完整候选说明 = {g6 - g7:+.2f}")
    print("条件同时改变了措辞、信息量等；没有通用的 2 nats 合格线。")
    print("cond7 只排除完整候选串，仍可能包含所测首 token；不代表排除了词面提示。")

    # ---------- 2b) 子集偏置体检（审查问题合集 7 的 Y1）----------
    # cond7 只覆盖"能写出无泄漏解释"的那些术语，是**非随机子集**。
    # 所有 cond6 vs cond7 的对比都建立在它上面，所以必须**同时报子集与全量**，
    # 否则读者会把子集上的效应量当成全量结论。
    print(f"\n【表 2b】子集偏置体检（Y1）：同一条件在 cond7 子集 与 全量 上的增益")
    prev = load(main_tag)
    full = [t for t, v in prev.items()
            if "cond2_gaming" in v and "cond3_glossary" in v]
    sub3 = st.mean([prev[t]["cond3_glossary"] - prev[t]["cond2_gaming"] for t in subset])
    full3 = st.mean([prev[t]["cond3_glossary"] - prev[t]["cond2_gaming"] for t in full])
    print(f"  cond7 子集 n={len(subset):<4} cond3 增益 {sub3:+.2f}")
    print(f"  全量     n={len(full):<4} cond3 增益 {full3:+.2f}")
    _bias = (sub3 - full3) / abs(full3) if full3 else float("nan")
    print(f"  → 子集与全量相对差 {_bias:+.1%}（描述性差异，不作合格判定）")
    print("  ⚠️ 报 cond6/cond7 对比时，必须同时给出上面两行；"
          f"正文里要写「该对比限于 {len(subset)} 个可写出无泄漏解释的术语」。")

    # ---------- 3) 字面照抄的直查 ----------
    # 更硬的判据：cond7 的 prompt 里**没有**候选串，所以模型不可能"抄到"。
    # 直接看模型在 cond7 下选游戏义的比例，与 cond6 比。
    print(f"\n【表 4】偏游戏义占比（同一批 {len(subset)} 个术语）")
    print(f"{'条件':<26}{'比例':>9}{'n':>6}")
    cond7_rows = {}
    p7 = BASE / f"{args.tag}.jsonl"
    for line in p7.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if r["term"] in EXCLUDE or r["condition"] != "cond7_glossary_clean":
            continue
        if r.get("margin_readout") is None:
            continue
        cond7_rows.setdefault(r["term"], r["margin_readout"] > 0)
    for cond in ("cond2_gaming", "cond3_glossary", "cond6_glossary_explain"):
        k = sum(1 for t in subset if main[t][cond] > 0)
        print(f"  {LBL[cond]:<24}{k/len(subset):>9.1%}{len(subset):>6}")
    if cond7_rows:
        sub7 = [t for t in subset if t in cond7_rows]
        k = sum(1 for t in sub7 if cond7_rows[t])
        print(f"  {LBL['cond7_glossary_clean']:<24}{k/len(sub7):>9.1%}{len(sub7):>6}")

    if args.json:
        Path(args.json).write_text(json.dumps(
            {"tag": args.tag, "main_tag": main_tag, "n_subset": len(subset), "gains": res},
            ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\n写出 {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
