#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""多尺度对比 —— 把同一份语料上跑的各模型并排比较。

用法：
    .venv/bin/python scripts/14_multiscale.py                       # 自动找所有 exp224* 
    .venv/bin/python scripts/14_multiscale.py --tags exp224-05b exp224 exp224-7b exp224-14b
    .venv/bin/python scripts/14_multiscale.py --include-instruct    # 把 instruct 也列进来

输出四张表：
    1. 六（七）条件的均值 + 偏游戏义占比
    2. 三组关键对比的效应量 + 95% CI
    3. 命中率三口径（严格 / 宽松 / 来源拆分）
    4. 按语义漂移类型的语境效应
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
EXCLUDE = {"burst", "push", "flash", "skip", "tempo", "drop", "lock", "life"}
COND_ORDER = ["cond0_noctx", "cond1_default", "cond2_gaming", "cond3_glossary",
              "cond4_frame_everyday", "cond5_frame_gaming", "cond6_glossary_explain"]
LBL = {
    "cond0_noctx": "无语境", "cond1_default": "日常句", "cond2_gaming": "游戏句",
    "cond3_glossary": "术语表(译法)", "cond4_frame_everyday": "日常框架",
    "cond5_frame_gaming": "游戏框架", "cond6_glossary_explain": "术语表(解释)",
}


def zh_only(s: str) -> str:
    return "".join(c for ch in [s or ""] for c in ch if "\u4e00" <= c <= "\u9fff")


def load(tag: str):
    p = BASE / f"{tag}.jsonl"
    if not p.exists():
        return None
    rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    return [r for r in rows if r.get("term") not in EXCLUDE]


def mean_ci(vals: list[float], n_boot: int = 2000, seed: int = 0):
    import random
    if len(vals) < 3:
        return (float("nan"), float("nan"))
    rnd = random.Random(seed)
    n = len(vals)
    ms = sorted(sum(vals[rnd.randrange(n)] for _ in range(n)) / n for _ in range(n_boot))
    return ms[int(0.025 * n_boot)], ms[int(0.975 * n_boot) - 1]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tags", nargs="*", default=[])
    ap.add_argument("--include-instruct", action="store_true")
    args = ap.parse_args()

    if args.tags:
        tags = args.tags
    else:
        tags = []
        for cand in ("exp224-05b", "exp224", "exp224-7b", "exp224-14b"):
            if (BASE / f"{cand}.jsonl").exists():
                tags.append(cand)
        if args.include_instruct:
            for cand in ("exp224-05b-instruct", "exp224-15b-instruct", "exp224-7b-instruct"):
                if (BASE / f"{cand}.jsonl").exists():
                    tags.append(cand)

    data = {}
    for t in tags:
        rows = load(t)
        if rows:
            data[t] = rows
    if not data:
        print("没有可用的结果文件")
        return 1

    print(f"== 多尺度对比 ==  模型数 {len(data)}: {', '.join(data)}\n")

    # ---------- 表 1：各条件 ----------
    print("【表 1】各条件均值（正=偏游戏义，nats） / 括号内为偏游戏义占比")
    print(f"{'条件':<16}" + "".join(f"{t:>22}" for t in data))
    for c in COND_ORDER:
        cells = []
        for t, rows in data.items():
            v = [r["margin_readout"] for r in rows if r["condition"] == c and r.get("margin_readout") is not None]
            if v:
                share = sum(1 for x in v if x > 0) / len(v)
                cells.append(f"{st.mean(v):>+9.2f} ({share:>5.1%})")
            else:
                cells.append(f"{'-':>22}")
        print(f"{LBL[c]:<16}" + "".join(f"{x:>22}" for x in cells))

    # ---------- 表 2：三组对比 ----------
    print(f"\n【表 2】三组关键对比（配对差值 + 95% CI）")
    pairs = [("语境强度", "cond1_default", "cond2_gaming"),
             ("纯框架", "cond4_frame_everyday", "cond5_frame_gaming"),
             ("术语表(译法)", "cond2_gaming", "cond3_glossary"),
             ("术语表(解释)", "cond2_gaming", "cond6_glossary_explain"),
             ("译法 vs 解释", "cond6_glossary_explain", "cond3_glossary")]
    print(f"{'对比':<16}" + "".join(f"{t:>26}" for t in data))
    for name, ca, cb in pairs:
        cells = []
        for t, rows in data.items():
            by = {}
            for r in rows:
                if r.get("margin_readout") is not None:
                    by.setdefault(r["term"], {})[r["condition"]] = r["margin_readout"]
            d = [v[cb] - v[ca] for v in by.values() if ca in v and cb in v]
            if len(d) >= 3:
                lo, hi = mean_ci(d)
                cells.append(f"{st.mean(d):>+8.2f} [{lo:+.1f},{hi:+.1f}]")
            else:
                cells.append(f"{'-':>26}")
        print(f"{name:<16}" + "".join(f"{x:>26}" for x in cells))

    # ---------- 表 3：命中率 ----------
    print(f"\n【表 3】命中率三口径（严格=下界 / 宽松=上界 / 来源拆分）")
    print(f"{'模型':<22}{'n':>6}{'严格':>8}{'宽松':>8}{'仅日常':>8}{'仅游戏':>8}")
    for t, rows in data.items():
        n = len(rows)
        oe = sum(1 for r in rows if r.get("decode_top1_is_everyday") and not r.get("decode_top1_is_gaming"))
        og = sum(1 for r in rows if r.get("decode_top1_is_gaming") and not r.get("decode_top1_is_everyday"))
        loose = sum(1 for r in rows if (r.get("decode_top1") or "").strip()
                    and ((r.get("decode_top1") or "").strip() in r["cand_everyday"]
                         or (r.get("decode_top1") or "").strip() in r["cand_gaming"]))
        print(f"{t:<22}{n:>6}{(oe+og)/n:>8.0%}{loose/n:>8.0%}{oe:>8}{og:>8}")

    # ---------- 表 4：按类型 ----------
    print(f"\n【表 4】按语义漂移类型的语境效应（cond2 − cond1）")
    print(f"{'类型':<14}" + "".join(f"{t:>16}" for t in data))
    types = sorted({r["shift_type"] for rows in data.values() for r in rows})
    for stype in types:
        cells = []
        for t, rows in data.items():
            by = {}
            for r in rows:
                if r["shift_type"] == stype and r.get("margin_readout") is not None:
                    by.setdefault(r["term"], {})[r["condition"]] = r["margin_readout"]
            d = [v["cond2_gaming"] - v["cond1_default"] for v in by.values()
                 if "cond1_default" in v and "cond2_gaming" in v]
            cells.append(f"{st.mean(d):>+9.2f} (n={len(d)})" if len(d) >= 3 else f"{'-':>16}")
        print(f"{stype:<14}" + "".join(f"{x:>16}" for x in cells))

    print("\n注：instruct 的提示词格式与 base 不同（chat 模板 + chat 风格示例），")
    print("    所以 instruct 与 base **只能比模式，不能相减绝对数字**。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
