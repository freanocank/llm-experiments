#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""跨家族复现分析 —— 交接文档实验 4。

核心问题：**主结论（语境/框架/术语表三组效应）在不同模型家族上是否复现？**

## 三条硬约束（交接文档要求）

1. **只谈"模式是否复现"，不谈绝对数字相等**——不同家族的分词器、训练数据、
   尺寸都不同，绝对 nats 没有可比性。
2. **首 token 碎片率 > 5% 的模型必须改用整串口径**。
   先跑 `13_tokenizer_health.py`，本脚本会读它的结果并自动提示。
   （Qwen 系实测 0%，Llama 系 18% → Llama 不能走 `margin_readout`）
3. 语料、prompt、条件必须与 1.5B 完全一致（都是 `exp224*`）。

## 判据

- **方向一致**：五个家族的三组效应符号应相同
- **量级可比**：效应量在同一数量级（不是"相等"）
- **类型排序**：五类术语的语境效应排序应大致相同

用法：
    .venv/bin/python scripts/15_crossfamily.py
    .venv/bin/python scripts/15_crossfamily.py --tags exp224 exp224-llama1b exp224-yi9b
"""

from __future__ import annotations

import argparse
import json
import math
import statistics as st
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "results" / "baseline"
HEALTH = ROOT / "results" / "analysis" / "tokenizer_health.json"
EXCLUDE = {"burst", "push", "flash", "skip", "tempo", "drop", "lock", "life"}

LBL = {
    "cond0_noctx": "无语境", "cond1_default": "日常句", "cond2_gaming": "游戏句",
    "cond3_glossary": "术语表", "cond4_frame_everyday": "日常框架",
    "cond5_frame_gaming": "游戏框架", "cond6_glossary_explain": "术语表(解释)",
}
MODEL_LABEL = {
    "exp224": "Qwen2.5-1.5B", "exp224-05b": "Qwen2.5-0.5B", "exp224-7b": "Qwen2.5-7B",
    "exp224-14b": "Qwen2.5-14B",
}


MIN_ROWS = 1200          # 进度门槛：不足则视为"仍在跑"，不纳入对比


def load(tag: str):
    p = BASE / f"{tag}.jsonl"
    if not p.exists():
        return None
    rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    rows = [r for r in rows if r.get("term") not in EXCLUDE]
    if len(rows) < MIN_ROWS:
        print(f"  ⏳ {tag}: 只有 {len(rows)} 行（<{MIN_ROWS}），判定为仍在跑，本次不纳入")
        return None
    return rows


def effects(rows: list[dict]) -> dict:
    by: dict[str, dict[str, float]] = {}
    for r in rows:
        if r.get("margin_readout") is not None:
            by.setdefault(r["term"], {})[r["condition"]] = r["margin_readout"]
    out = {}
    for name, ca, cb in (("语境", "cond1_default", "cond2_gaming"),
                         ("框架", "cond4_frame_everyday", "cond5_frame_gaming"),
                         ("术语表", "cond2_gaming", "cond3_glossary"),
                         ("术语表(解释)", "cond2_gaming", "cond6_glossary_explain")):
        d = [v[cb] - v[ca] for v in by.values() if ca in v and cb in v]
        out[name] = st.mean(d) if len(d) >= 3 else float("nan")
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tags", nargs="*", default=[])
    args = ap.parse_args()

    tags = args.tags or [t for t in
                         ("exp224", "exp224-05b", "exp224-7b", "exp224-14b",
                          "exp224-15b-instruct", "exp224-05b-instruct", "exp224-7b-instruct",
                          "exp224-14b-instruct")
                         if (BASE / f"{t}.jsonl").exists()]
    # 跨家族（下载完才会出现）
    for p in sorted(BASE.glob("exp224-llama*.jsonl")) + sorted(BASE.glob("exp224-internlm*.jsonl")) \
            + sorted(BASE.glob("exp224-yi*.jsonl")) + sorted(BASE.glob("exp224-deepseek*.jsonl")):
        t = p.stem
        if t not in tags:
            tags.append(t)

    data = {t: load(t) for t in tags}
    data = {t: r for t, r in data.items() if r}

    # 体检结果 → 提示哪些模型不能用首 token 口径
    frag = {}
    if HEALTH.exists():
        for h in json.loads(HEALTH.read_text(encoding="utf-8")):
            frag[h["model"]] = h["first_token_frag_rate"]

    print(f"== 跨家族复现 ==")
    print(f"可用结果 {len(data)} 个: {', '.join(data)}\n")

    print("【表 1】三组效应（正=推向游戏义，nats）")
    print(f"{'模型':<26}{'语境':>10}{'框架':>10}{'术语表':>10}{'术语表(解释)':>14}")
    for t, rows in data.items():
        e = effects(rows)
        print(f"{MODEL_LABEL.get(t, t):<26}{e['语境']:>+10.2f}{e['框架']:>+10.2f}"
              f"{e['术语表']:>+10.2f}{e['术语表(解释)']:>+14.2f}")

    print(f"\n【表 2】方向一致性检查")
    for t, rows in data.items():
        e = effects(rows)
        signs = [("语境", e["语境"]), ("框架", e["框架"]), ("术语表", e["术语表"])]
        ok = all(v > 0 for _, v in signs if not math.isnan(v))
        print(f"  {MODEL_LABEL.get(t, t):<26} " +
              " ".join(f"{n}={v:+.2f}" for n, v in signs) + ("  ✅ 三组同向" if ok else "  ❌ 有反向"))

    print(f"\n【表 3】五类术语的语境效应排序")
    types = sorted({r["shift_type"] for rows in data.values() for r in rows})
    print(f"{'模型':<26}" + "".join(f"{ty:>12}" for ty in types))
    for t, rows in data.items():
        by: dict[str, dict[str, dict[str, float]]] = {}
        for r in rows:
            if r.get("margin_readout") is not None:
                by.setdefault(r["shift_type"], {}).setdefault(r["term"], {})[r["condition"]] = r["margin_readout"]
        cells = []
        for ty in types:
            d = [v["cond2_gaming"] - v["cond1_default"] for v in by.get(ty, {}).values()
                 if "cond1_default" in v and "cond2_gaming" in v]
            cells.append(f"{st.mean(d):>+12.2f}" if len(d) >= 3 else f"{'-':>12}")
        print(f"{MODEL_LABEL.get(t, t):<26}" + "".join(cells))

    print(f"\n【表 4】命中率（任务遵守度）")
    print(f"{'模型':<26}{'n':>6}{'严格':>8}{'宽松':>8}")
    for t, rows in data.items():
        n = len(rows)
        oe = sum(1 for r in rows if r.get("decode_top1_is_everyday") and not r.get("decode_top1_is_gaming"))
        og = sum(1 for r in rows if r.get("decode_top1_is_gaming") and not r.get("decode_top1_is_everyday"))
        loose = sum(1 for r in rows if (r.get("decode_top1") or "").strip()
                    and ((r.get("decode_top1") or "").strip() in r["cand_everyday"]
                         or (r.get("decode_top1") or "").strip() in r["cand_gaming"]))
        flag = ""
        key = [k for k in frag if MODEL_LABEL.get(t, t).split("-")[0] in k]
        if key and frag.get(key[0], 0) > 0.05:
            flag = f"  ⚠️ 首 token 碎片 {frag[key[0]]:.1%} → 该模型须用整串口径"
        print(f"{MODEL_LABEL.get(t, t):<26}{n:>6}{(oe+og)/n:>8.0%}{loose/n:>8.0%}{flag}")

    print("\n判据（交接文档）：")
    print("  1. 三组效应**符号一致** → 模式复现")
    print("  2. 效应量在**同一数量级**（不是相等）")
    print("  3. 五类术语的排序**大致相同**")
    print("  ⚠️ 首 token 碎片率 > 5% 的模型必须改用整串口径，其 margin_readout 不可用")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
