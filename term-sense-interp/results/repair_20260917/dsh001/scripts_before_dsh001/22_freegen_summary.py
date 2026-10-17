#!/usr/bin/env python
"""Reclassify saved generations without inference or overwriting source rows.

Exact strings are lexical adherence, not semantic accuracy. A stratified random
sample is exported separately from its model/condition key for assisted review.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import random

from _evaluation import classify_literal, LABELS

ROOT = Path(__file__).resolve().parent.parent
EXCLUDE = {"burst", "push", "flash", "skip", "tempo", "drop", "lock", "life"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--files", nargs="+")
    ap.add_argument("--out-dir", default=str(ROOT / "results/repair_20260917"))
    ap.add_argument("--sample-source", default="freegen_freegen-15b.jsonl")
    ap.add_argument("--seed", type=int, default=20260917)
    args = ap.parse_args()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    dataset = [json.loads(l) for l in (ROOT / "data/processed/dataset.jsonl").read_text().splitlines() if l.strip()]
    ds = {(r["term"], r["condition"]): r for r in dataset if r["term"] not in EXCLUDE}
    files = [Path(f) for f in args.files] if args.files else sorted((ROOT / "results/analysis").glob("freegen_*.jsonl"))
    summary, sample_rows = {}, []
    for path in files:
        raw = path.read_bytes()
        rows = [json.loads(l) for l in raw.decode().splitlines() if l.strip()]
        keys = [(r["term"], r["condition"]) for r in rows]
        if len(keys) != len(set(keys)):
            raise ValueError(f"重复记录：{path}")
        for r, key in zip(rows, keys):
            if key not in ds or any(r[c] != ds[key][c] for c in ("cand_everyday", "cand_gaming")):
                raise ValueError(f"当前数据集无法对应历史记录：{path.name} {key}")
        revised, grouped = [], defaultdict(list)
        for r in rows:
            rr = {**r, "legacy_judge": r.get("judge"),
                  **classify_literal(r["gen"], r["cand_everyday"], r["cand_gaming"])}
            rr["judge"] = rr["literal_label"]
            revised.append(rr)
            grouped[r["condition"]].append(rr)
        dest = out / (path.stem + ".literal-v2.jsonl")
        if dest.resolve() == path.resolve():
            raise ValueError("不能覆盖原始生成")
        dest.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in revised))
        summary[path.name] = {
            "source_sha256": hashlib.sha256(raw).hexdigest(), "rows": len(rows),
            "expected_rows": len(ds), "coverage_complete": set(keys) == set(ds),
            "run_identity": "legacy_not_verified", "semantic_accuracy": None,
            "conditions": {c: {"n": len(rr), "counts": dict(Counter(r["literal_label"] for r in rr)),
                               "extra_lines": sum(r["has_extra_lines"] for r in rr)}
                           for c, rr in sorted(grouped.items())},
        }
        if path.name == args.sample_source:
            rng = random.Random(args.seed)
            for condition in ("cond2_gaming", "cond3_glossary", "cond7_glossary_clean"):
                group = sorted(grouped[condition], key=lambda r: r["term"])
                sample_rows.extend(rng.sample(group, min(10, len(group))))
    rng = random.Random(args.seed)
    rng.shuffle(sample_rows)
    blind, key_rows = [], []
    for i, row in enumerate(sample_rows, 1):
        case = f"R{i:03d}"
        stimulus = ds[row["term"], row["condition"]]
        blind.append({"case_id": case, "term": row["term"], "sentence": stimulus["sentence"],
                      "everyday_candidate": row["cand_everyday"], "gaming_candidate": row["cand_gaming"],
                      "generation": row["gen"], "semantic_label": "not_reviewed", "reason": ""})
        key_rows.append({"case_id": case, "source": args.sample_source,
                         "condition": row["condition"], "term": row["term"],
                         "legacy_judge": row["legacy_judge"], "literal_label": row["literal_label"]})
    (out / "freegen_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2))
    (out / "review30_blind.json").write_text(json.dumps(blind, ensure_ascii=False, indent=2))
    (out / "review30_key.json").write_text(json.dumps(key_rows, ensure_ascii=False, indent=2))
    lines = ["# 自由生成：修复后的字面匹配汇总", "",
             "这些数字不是翻译准确率。原生成未改写；近义译法、错误答案和不完整回答均可能进入待复核。",
             "覆盖齐全仅表示键集合齐全，不表示历史运行身份已验证。cond7 分母与其他条件不同。", "",
             "| 文件 | 条件 | n | 游戏候选字面一致 | 日常候选字面一致 | 待复核 |",
             "|---|---|---:|---:|---:|---:|"]
    for name, entry in summary.items():
        for condition, values in entry["conditions"].items():
            c, n = values["counts"], values["n"]
            lines.append(f"| {name} | {condition} | {n} | {c.get('exact_gaming_candidate',0)} | {c.get('exact_everyday_candidate',0)} | {c.get('needs_review',0)} |")
    (out / "freegen_summary.md").write_text("\n".join(lines) + "\n")
    print(f"已重新分类 {sum(x['rows'] for x in summary.values())} 条已有输出；没有运行模型。")
    print(f"另抽取 {len(blind)} 条供复核，每条件最多 10 条；不是全体准确率估计。输出：{out}")


if __name__ == "__main__":
    main()
