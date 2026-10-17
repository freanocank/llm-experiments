#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""从冻结数据集里抽一小批记录做烟测输入（只读原数据，不改写）。

用法：
    .venv/bin/python scripts/24_dsh_make_smoke_dataset.py \
        --terms ace anchor bomb tank --out results/repair_20260917/dsh001/smoke/dataset_smoke.jsonl
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "processed" / "dataset.jsonl"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--terms", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    rows = [json.loads(l) for l in SRC.read_text(encoding="utf-8").splitlines() if l.strip()]
    want = set(args.terms)
    picked = [r for r in rows if r["term"] in want]
    missing = want - {r["term"] for r in picked}
    if missing:
        raise ValueError(f"数据集中找不到这些术语：{sorted(missing)}")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in picked), encoding="utf-8")
    print(f"写出 {out}（{len(picked)} 条，术语={sorted({r['term'] for r in picked})}）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
