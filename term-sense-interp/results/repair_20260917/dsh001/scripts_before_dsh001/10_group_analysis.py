#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""按语义漂移类型分组分析 —— 回答"哪一类术语最容易被语境说服"。

对每个 shift_type 输出：
    各条件下的均值与"偏游戏义比例"
    三个关键对比（语境强度 / 纯框架 / 术语表增益）的效应量与显著性
    样本量提醒（n < 30 只当线索）

用法：
    .venv/bin/python scripts/10_group_analysis.py --tag exp166
    .venv/bin/python scripts/10_group_analysis.py --tags exp166 exp166-7b
"""

from __future__ import annotations

import argparse
import json
import math
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
BASE = ROOT / "results" / "baseline"

# 复用 08_stats.py 的统计工具
from importlib import import_module  # noqa: E402
_stats = import_module("08_stats") if False else None  # noqa

sys.path.insert(0, str(ROOT / "scripts"))
import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("stats08", ROOT / "scripts" / "08_stats.py")
stats08 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(stats08)

# 首字相同的术语：首 token 口径不可用，必须排除
EXCLUDE = {"burst", "push", "flash", "skip", "tempo", "drop", "lock", "life"}
CONDS = ["cond0_noctx", "cond1_default", "cond2_gaming",
         "cond3_glossary", "cond4_frame_everyday", "cond5_frame_gaming"]
SHORT = {
    "cond0_noctx": "无语境", "cond1_default": "日常句", "cond2_gaming": "游戏句",
    "cond3_glossary": "术语表", "cond4_frame_everyday": "日常框架", "cond5_frame_gaming": "游戏框架",
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tags", nargs="+", default=["exp166"])
    args = ap.parse_args()

    for tag in args.tags:
        path = BASE / f"{tag}.jsonl"
        if not path.exists():
            print(f"[跳过] {path.name} 不存在")
            continue
        rows = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
        per: dict[str, dict[str, float]] = {}
        types: dict[str, str] = {}
        for r in rows:
            if r["term"] in EXCLUDE or r.get("margin_readout") is None:
                continue
            per.setdefault(r["term"], {})[r["condition"]] = r["margin_readout"]
            types[r["term"]] = r["shift_type"]

        by_type: dict[str, list[str]] = {}
        for t, v in per.items():
            if all(c in v for c in CONDS):
                by_type.setdefault(types[t], []).append(t)

        print(f"\n{'=' * 84}")
        print(f"== {tag} · 按语义漂移类型分组（正=偏游戏义，单位 nats）==")
        print(f"{'=' * 84}")
        print(f"{'类型':<12}{'n':>4}  " + "".join(f"{SHORT[c]:>9}" for c in CONDS))
        print("-" * 84)
        detail = {}
        for stype, terms in sorted(by_type.items(), key=lambda kv: -len(kv[1])):
            means = [st.mean([per[t][c] for t in terms]) for c in CONDS]
            flag = "" if len(terms) >= 30 else ("  ⚠️样本不足" if len(terms) < 15 else "  ⚠️偏小")
            print(f"{stype:<12}{len(terms):>4}  " + "".join(f"{m:>9.2f}" for m in means) + flag)
            detail[stype] = {"n": len(terms), "means": dict(zip(CONDS, [round(m, 3) for m in means]))}

        # 每类的三个关键对比
        print(f"\n{'类型':<12}{'n':>4}{'语境强度':>12}{'纯框架':>12}{'术语表':>12}   显著性（语境/框架/术语表）")
        print("-" * 84)
        # 先把所有 (类型 × 对比) 的 p 值收集起来，作为一个 family 统一做 BH 校正
        # （审稿意见 A6-2：早期版本完全没校正却标 ***）
        raw = []
        for stype, terms in sorted(by_type.items(), key=lambda kv: -len(kv[1])):
            if len(terms) < 5:
                continue
            for name, v in (("ctx", [per[t]["cond2_gaming"] - per[t]["cond1_default"] for t in terms]),
                            ("frm", [per[t]["cond5_frame_gaming"] - per[t]["cond4_frame_everyday"] for t in terms]),
                            ("glo", [per[t]["cond3_glossary"] - per[t]["cond2_gaming"] for t in terms])):
                _, _, p = stats08.paired_t(v, [0.0] * len(v))
                raw.append((stype, name, v, p))
        adj = stats08.bh_fdr([p for *_, p in raw])
        idx = 0
        for stype, terms in sorted(by_type.items(), key=lambda kv: -len(kv[1])):
            if len(terms) < 5:
                continue
            vals, sigs = {}, []
            for _ in range(3):
                _, name, v, _p = raw[idx]
                vals[name] = v
                sigs.append(stats08.star(adj[idx]) or "n.s.")
                idx += 1
            ctx, frm, glo = vals["ctx"], vals["frm"], vals["glo"]
            sig = " / ".join(sigs)
            print(f"{stype:<12}{len(terms):>4}{st.mean(ctx):>+12.2f}{st.mean(frm):>+12.2f}"
                  f"{st.mean(glo):>+12.2f}   {sig}")
            detail[stype].update({
                "context_effect": round(st.mean(ctx), 3),
                "frame_effect": round(st.mean(frm), 3),
                "glossary_effect": round(st.mean(glo), 3),
            })

        # 胜出率
        print(f"\n{'类型':<12}{'n':>4}  " + "".join(f"{SHORT[c]:>9}" for c in CONDS) + "   （偏游戏义的术语占比）")
        print("-" * 84)
        for stype, terms in sorted(by_type.items(), key=lambda kv: -len(kv[1])):
            rates = [sum(1 for t in terms if per[t][c] > 0) / len(terms) for c in CONDS]
            print(f"{stype:<12}{len(terms):>4}  " + "".join(f"{r:>9.0%}" for r in rates))
            detail[stype]["share_gaming"] = dict(zip(CONDS, [round(r, 3) for r in rates]))

        out = ROOT / "results" / "analysis" / f"by_type_{tag}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(detail, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\n写出 {out.relative_to(ROOT)}")

    print("\n说明：语境强度 = 游戏句 − 日常句；纯框架 = 游戏框架 − 日常框架（单变量）；")
    print("      术语表 = 游戏句+术语表 − 游戏句。")
    print("      显著性 = 配对 t 检验 + **BH FDR 校正**（所有 类型×对比 登记为一个 family）。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
