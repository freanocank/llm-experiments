#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""汇总 02_extract.py 的产物，产出博客里要用的核心数字。

义项边际（sense margin）约定：**正值 = 模型偏向游戏义**，负值 = 偏向日常义。
    0 附近 = 模型自己也没拿定主意。

用法：
    .venv/bin/python scripts/03_analyze.py --tag qwen2.5-1.5b
"""

from __future__ import annotations

import argparse
import json
import math
import statistics as st
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "results" / "baseline"
OUT = ROOT / "results" / "baseline"

COND_LABEL = {
    "cond0_noctx": "无语境（只有词）",
    "cond1_default": "日常语境句",
    "cond2_gaming": "游戏语境句",
    "cond3_glossary": "游戏句 + 术语表",
    "cond4_frame_everyday": "歧义句 + 日常框架",
    "cond5_frame_gaming": "歧义句 + 游戏框架",
}
COND_ORDER = list(COND_LABEL)


def _ok(v) -> bool:
    return v is not None and not (isinstance(v, float) and math.isnan(v))


def summarize(values: list[float]) -> dict:
    vals = [v for v in values if v is not None and not math.isnan(v)]
    if not vals:
        return {"n": 0}
    pos = sum(1 for v in vals if v > 0)
    return {
        "n": len(vals),
        "mean": round(st.mean(vals), 3),
        "median": round(st.median(vals), 3),
        "sd": round(st.pstdev(vals), 3) if len(vals) > 1 else 0.0,
        "min": round(min(vals), 3),
        "max": round(max(vals), 3),
        "share_gaming": round(pos / len(vals), 3),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="qwen2.5-1.5b")
    # margin_gain 是基线校正后的核心指标（见 02b_neutral.py）；
    # 若该文件不存在则回退到未校正口径。
    ap.add_argument("--metric", default="auto",
                    choices=["auto", "margin_gain", "margin_rest_norm",
                             "margin_seq_norm", "margin_first_soft"])
    args = ap.parse_args()

    path = BASE / f"{args.tag}.jsonl"
    gain_path = BASE / f"{args.tag}_gain.jsonl"
    if args.metric == "auto":
        if gain_path.exists():
            path, args.metric = gain_path, "margin_gain"
        else:
            args.metric = "margin_seq_norm"
            print("[提示] 还没跑 02b_neutral.py，用的是未校正口径；建议先跑它。")
    elif args.metric in ("margin_gain", "margin_rest_norm", "margin_first_soft2") and gain_path.exists():
        path = gain_path
    rows = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    terms = sorted({r["term"] for r in rows})

    # ---------- 1. 行为基线：按条件 ----------
    by_cond: dict[str, list[float]] = defaultdict(list)
    for r in rows:
        by_cond[r["condition"]].append(r.get(args.metric))

    print(f"== {args.tag} · 指标 {args.metric} ==")
    print(f"{'条件':<22}{'n':>4}{'均值':>9}{'中位':>9}{'胜出率':>9}")
    for c in COND_ORDER:
        s = summarize(by_cond.get(c, []))
        if s["n"]:
            print(f"{COND_LABEL[c]:<22}{s['n']:>4}{s['mean']:>9.2f}{s['median']:>9.2f}{s['share_gaming']:>9.2%}")

    # ---------- 1b. 匹配框架对照（本轮最干净的单变量对比）----------
    if by_cond.get("cond4_frame_everyday") and by_cond.get("cond5_frame_gaming"):
        e4 = summarize(by_cond["cond4_frame_everyday"])
        g5 = summarize(by_cond["cond5_frame_gaming"])
        print(f"\n-- 匹配框架（同一句歧义句，只换框架句）--")
        print(f"   日常框架 均值={e4['mean']:.2f} 游戏义胜出率={e4['share_gaming']:.1%}")
        print(f"   游戏框架 均值={g5['mean']:.2f} 游戏义胜出率={g5['share_gaming']:.1%}")
        print(f"   框架效应 = {g5['mean'] - e4['mean']:+.2f} nats")

    # ---------- 2. 每个术语的完整画像 ----------
    profile: dict[str, dict] = {}
    for t in terms:
        rs = {r["condition"]: r for r in rows if r["term"] == t}
        if len(rs) < 4:
            continue
        def val(cond: str):
            return rs[cond].get(args.metric)

        profile[t] = {
            "shift_type": rs["cond2_gaming"]["shift_type"],
            "genre": rs["cond2_gaming"]["genre"],
            "noctx": val("cond0_noctx"),
            "everyday": val("cond1_default"),
            "gaming": val("cond2_gaming"),
            "glossary": val("cond3_glossary"),
            "frame_everyday": val("cond4_frame_everyday"),
            "frame_gaming": val("cond5_frame_gaming"),
        }

    # ---------- 3. 三类行为模式 ----------
    default_everyday = [t for t, p in profile.items() if _ok(p["noctx"]) and p["noctx"] < 0]
    ctx_flips = [t for t, p in profile.items()
                 if _ok(p["everyday"]) and _ok(p["gaming"]) and p["everyday"] < 0 < p["gaming"]]
    ctx_fails = [t for t, p in profile.items() if _ok(p["gaming"]) and p["gaming"] < 0]
    gloss_rescues = [t for t in ctx_fails if _ok(profile[t]["glossary"]) and profile[t]["glossary"] > 0]
    lens_fail = [t for t, p in profile.items() if _ok(p["everyday"]) and p["everyday"] >= 0]

    print(f"\n-- 术语级模式（共 {len(profile)} 词）--")
    print(f"无语境时默认走日常义      : {len(default_everyday):>3} 词 "
          f"({len(default_everyday) / max(1, len(profile)):.0%})")
    print(f"日常句偏向日常、游戏句翻转 : {len(ctx_flips):>3} 词")
    print(f"给了游戏句仍不走游戏义     : {len(ctx_fails):>3} 词  <- 候选的『知道但没调用 / 压根不知道』")
    print(f"  其中术语表能救回来的     : {len(gloss_rescues):>3} 词  <- 更像『知道但没调用』")
    print(f"日常句里反而偏游戏义       : {len(lens_fail):>3} 词  <- 需要人工核查的异常")

    # ---------- 3b. 机制证据：游戏义在中间层曾经出现过吗 ----------
    # 判断标准：在"给了游戏句却仍没选游戏义"的词里，
    #   若逐层硬读数在**非最后层**曾经明显为正（> PEAK_THRESH），说明模型中途"想到了"游戏义，
    #   只是最后没被采纳 —— 这才是"知道但没调用"的机制证据；
    #   全程为负 = 更像"压根没这个表征"。
    PEAK_THRESH = 0.5
    knew_but_unused, never_represented = [], []
    for r in rows:
        if r["condition"] != "cond2_gaming":
            continue
        t = r["term"]
        if t not in ctx_fails:
            continue
        seq = [v for v in (r.get("margin_by_layer") or []) if v is not None and not math.isnan(v)]
        mid = seq[:-1] if len(seq) > 1 else seq
        peak = max(mid) if mid else float("-inf")
        (knew_but_unused if peak > PEAK_THRESH else never_represented).append(t)

    print(f"\n-- 机制分类（只看 {len(ctx_fails)} 个失败样本）--")
    print(f"  中层曾出现游戏义、后层被压掉（知道但没调用）: {len(knew_but_unused):>3} 词 {knew_but_unused[:8]}")
    print(f"  全程未出现游戏义（更像压根不知道）          : {len(never_represented):>3} 词 {never_represented[:8]}")

    # ---------- 4. 按语义漂移类型 ----------
    print("\n-- 按语义漂移类型（游戏句下的边际均值）--")
    by_type: dict[str, list[float]] = defaultdict(list)
    for t, p in profile.items():
        if _ok(p["gaming"]):
            by_type[p["shift_type"]].append(p["gaming"])
    for k, v in sorted(by_type.items(), key=lambda kv: -st.mean(kv[1])):
        print(f"  {k:<24} n={len(v):<3} 均值={st.mean(v):>7.2f}  胜出率={sum(1 for x in v if x > 0) / len(v):>6.1%}")

    # ---------- 5. Logit lens：义项在第几层被决定 ----------
    n_layers = None
    layer_curve: dict[int, list[float]] = defaultdict(list)
    for r in rows:
        # 只在"游戏句"条件下看层曲线：这是义项必须被翻转的那一类
        if r["condition"] not in ("cond2_gaming", "cond1_default"):
            continue
        seq = r.get("margin_by_layer") or []
        n_layers = len(seq) if seq else n_layers
        for l, v in enumerate(seq):
            if v is None or math.isnan(v):
                continue
            layer_curve[(r["condition"], l)].append(v)

    lens_out = {}
    if layer_curve:
        print("\n-- 层曲线（硬读数边际，正=偏游戏义）--")
        marks = [0, n_layers // 4, n_layers // 2, 3 * n_layers // 4, n_layers - 1]
        print(f"  {'层':>4}  {'日常句':>9}  {'游戏句':>9}  {'差值':>9}")
        for l in marks:
            e = layer_curve.get(("cond1_default", l), [])
            g = layer_curve.get(("cond2_gaming", l), [])
            if e and g:
                em, gm = st.mean(e), st.mean(g)
                print(f"  {l:>4}  {em:>9.2f}  {gm:>9.2f}  {gm - em:>9.2f}")
                lens_out[l] = {"everyday": round(em, 3), "gaming": round(gm, 3), "diff": round(gm - em, 3)}

        # 首次由负转正的层（平均意义上）
        flip_layer = None
        for l in range(n_layers or 0):
            e = layer_curve.get(("cond1_default", l), [])
            g = layer_curve.get(("cond2_gaming", l), [])
            if e and g and st.mean(g) - st.mean(e) > 0:
                flip_layer = l
                break
        print(f"  平均意义上『游戏句开始领先日常句』的层: {flip_layer}")
    else:
        flip_layer = None

    # ---------- 输出 ----------
    res = {
        "tag": args.tag, "metric": args.metric, "n_terms": len(profile),
        "by_condition": {c: summarize(v) for c, v in by_cond.items()},
        "patterns": {
            "default_everyday": default_everyday,
            "context_flips": ctx_flips,
            "context_fails": ctx_fails,
            "glossary_rescues": gloss_rescues,
            "everyday_sentence_prefers_gaming": lens_fail,
            "knew_but_unused": knew_but_unused,
            "never_represented": never_represented,
            "peak_threshold": PEAK_THRESH,
        },
        "by_shift_type": {k: summarize(v) for k, v in by_type.items()},
        "layer_curve": lens_out,
        "first_flip_layer": flip_layer,
        "per_term": profile,
    }
    outp = OUT / f"{args.tag}_summary.json"
    outp.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n写出 {outp.relative_to(ROOT)}")

    csv = OUT / f"{args.tag}_per_term.csv"
    with csv.open("w", encoding="utf-8") as f:
        f.write("term,shift_type,noctx,everyday,gaming,glossary,frame_everyday,frame_gaming\n")
        for t, p in sorted(profile.items(),
                            key=lambda kv: (kv[1]["gaming"] is None, kv[1]["gaming"] or 0)):
            f.write(f"{t},{p['shift_type']},{p['noctx']},{p['everyday']},{p['gaming']},"
                    f"{p['glossary']},{p['frame_everyday']},{p['frame_gaming']}\n")
    print(f"写出 {csv.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
