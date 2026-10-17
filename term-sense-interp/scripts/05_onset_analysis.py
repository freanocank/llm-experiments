#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""对每题已存的逐候选 log-prob 做离线重算，得到**干净且自洽**的义项边际。

为什么不直接用 02b_neutral.py 的 margin_gain
--------------------------------------------
`margin_gain = (gaming在语境下的分数 - gaming在中性下的分数) - (everyday同理)`。
这个量对"匹配框架"条件（cond4 vs cond5）恒等于 0——因为框架句不改变
"同一术语、同一候选、同一位置"的中性基线，两边一减就抵消了。
所以它适合横向比较"不同语境强度"，但不适合比较"两个框架"。

这里统一改用一个和基线无关的口径（**onset-normalized contrast**）：

    对每个候选 c：只取**第一个续写 token** 的 log-prob
    再减掉同一个候选在**裸词 prompt** 下的首 token log-prob（去掉候选常用度）
    值越小说明"该候选的首字在中文里本来就常用"，减掉它才比得公平
    margin = score(gaming) - score(everyday)

为什么只取第一个 token：
- 判别力最强的就是这个位置（"增益"的「增」vs"爱好者"的"爱"）；
- 不跨 token 平均就没有长度偏置（这是 02b 里 seq 口径的老问题）；
- 共享首字的术语（burst/flash）这个口径无效，会被单独标出来排除。

产出：results/baseline/<tag>_onsetsummary.json + 控制台表格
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

COND_LABEL = {
    "cond0_noctx": "无语境（裸词）",
    "cond1_default": "日常语境句",
    "cond2_gaming": "游戏语境句",
    "cond3_glossary": "游戏句 + 术语表",
    "cond4_frame_everyday": "歧义句 + 日常框架",
    "cond5_frame_gaming": "歧义句 + 游戏框架",
}
COND_ORDER = list(COND_LABEL)
# 首字相同的术语：首 token 口径不可用，必须排除
EXCLUDE = {"burst", "push", "flash", "skip", "tempo", "drop", "lock", "life"}   # 两义项中文首字相同，首 token 口径不可用


def summarize(vals: list[float]) -> dict:
    vals = [v for v in vals if v is not None and not isinstance(v, float) or (v is not None and not math.isnan(v))]
    vals = [v for v in vals if v is not None and not math.isnan(v)]
    if not vals:
        return {"n": 0}
    return {
        "n": len(vals),
        "mean": round(st.mean(vals), 3),
        "median": round(st.median(vals), 3),
        "sd": round(st.pstdev(vals), 3) if len(vals) > 1 else 0.0,
        "share_gaming": round(sum(1 for v in vals if v > 0) / len(vals), 3),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="qwen2.5-1.5b-v3")
    ap.add_argument("--exclude-shared-onset", action="store_true", default=True)
    args = ap.parse_args()

    rows = [json.loads(l) for l in (BASE / f"{args.tag}.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    neut = json.loads((BASE / f"{args.tag}_neutral.json").read_text(encoding="utf-8"))

    def onset(row: dict, role: str) -> float | None:
        lps = row.get(f"{role}_logprobs") or []
        return lps[0] if lps else None

    # 有 margin_term 就优先用它：那是"术语位置"的读数，与 patching 干预位置重合。
    # 没有（比如旧的 cond0-3）才退回 onset 口径。
    # 口径**分列**，不再回退混合（审查 问题合集 1 问题 3 / 问题合集 3 第五节）：
    # 早期版本对 margin_term 缺失的行退回 onset 口径并混进同一均值，
    # 导致同一条件在不同脚本下出现不同 n 与不同均值。
    use_term = sum(1 for r in rows if r.get("margin_readout") is not None)
    say_term = use_term > 0

    per_term: dict[str, dict] = {}
    by_cond: dict[str, list[float]] = defaultdict(list)
    for r in rows:
        t = r["term"]
        if args.exclude_shared_onset and t in EXCLUDE:
            continue
        if r.get("margin_readout") is not None:
            margin = r["margin_readout"]      # 主指标：末位（答案位）
        elif r.get("margin_term") is not None:
            margin = r["margin_term"]         # 探针：术语位（分列报告，不混合）
        else:
            e, g = onset(r, "everyday"), onset(r, "gaming")
            if e is None or g is None:
                continue
            n_e, n_g = neut[t]["e_first"], neut[t]["g_first"]
            if n_e is None or n_g is None:
                continue
            # 去掉候选首字本身的常用度（裸词基线）
            margin = (g - n_g) - (e - n_e)
        by_cond[r["condition"]].append(margin)
        per_term.setdefault(t, {"shift_type": r["shift_type"], "genre": r["genre"]})[r["condition"]] = round(margin, 3)

    metric_name = ("末位读数 margin_readout（主指标）" if say_term
                   else "onset-normalized（无 margin_readout，退回旧口径）")
    print(f"== {args.tag} · {metric_name} · 排除 {sorted(EXCLUDE)} ==")
    if say_term:
        print(f"   术语位置读数覆盖 {use_term}/{len(rows)} 条；缺失的退回 onset 口径")
    print(f"{'条件':<22}{'n':>4}{'均值':>9}{'中位':>9}{'游戏义胜出率':>13}")
    for c in COND_ORDER:
        s = summarize(by_cond.get(c, []))
        if s["n"]:
            print(f"{COND_LABEL[c]:<22}{s['n']:>4}{s['mean']:>9.2f}{s['median']:>9.2f}{s['share_gaming']:>13.1%}")

    # 关键对比
    print("\n-- 关键对比 --")
    pairs = [
        ("日常语境句", "游戏语境句", "cond1_default", "cond2_gaming", "语境强度效应"),
        ("歧义句 + 日常框架", "歧义句 + 游戏框架", "cond4_frame_everyday", "cond5_frame_gaming", "纯框架效应（单变量）"),
        ("游戏语境句", "游戏句 + 术语表", "cond2_gaming", "cond3_glossary", "术语表增益"),
    ]
    pair_out = {}
    for la, lb, ca, cb, name in pairs:
        a, b = summarize(by_cond.get(ca, [])), summarize(by_cond.get(cb, []))
        if a["n"] and b["n"]:
            d = b["mean"] - a["mean"]
            print(f"  {name:<22} {la} {a['mean']:+.2f} → {lb} {b['mean']:+.2f}   差 {d:+.2f}")
            pair_out[name] = {"from": la, "to": lb, "delta": round(d, 3),
                              "from_mean": a["mean"], "to_mean": b["mean"]}

    # 逐题配对检验：框架效应在多少术语上方向一致
    e4 = {t: v.get("cond4_frame_everyday") for t, v in per_term.items()}
    g5 = {t: v.get("cond5_frame_gaming") for t, v in per_term.items()}
    common = [t for t in e4 if e4[t] is not None and g5[t] is not None]
    if common:
        diffs = [g5[t] - e4[t] for t in common]
        n_pos = sum(1 for d in diffs if d > 0)
        print(f"\n  框架效应逐术语方向：{n_pos}/{len(common)} 个术语在游戏框架下更偏游戏义"
              f"（均值 {st.mean(diffs):+.2f} nats）")
        pair_out["frame_per_term"] = {"n": len(common), "n_positive": n_pos,
                                      "mean_delta": round(st.mean(diffs), 3)}

    out = {
        "tag": args.tag, "metric": "onset_normalized",
        "excluded_terms": sorted(EXCLUDE) if args.exclude_shared_onset else [],
        "by_condition": {c: summarize(v) for c, v in by_cond.items()},
        "contrasts": pair_out,
        "per_term": per_term,
    }
    (BASE / f"{args.tag}_onsetsummary.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n写出 results/baseline/{args.tag}_onsetsummary.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
