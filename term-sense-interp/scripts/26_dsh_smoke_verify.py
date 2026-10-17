#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把 DSH 001/002 的烟测证据压成一份可核对的小结（只读产物，不跑模型）。

输出：`results/repair_20260917/dsh002/evidence/verify_summary.json` + 终端表。

⚠️ **DSH 002 修正**：上一版不管检查结果如何都返回 0（"只打印 PASS"）。
现在每一项都落到一个**布尔断言**上；`--strict`（默认开启）时，
任何一项不成立 → **退出码 1**。要"只看看"可以显式加 `--no-strict`。

用法：
    .venv/bin/python scripts/26_dsh_smoke_verify.py            # 严格模式，失败非零退出
    .venv/bin/python scripts/26_dsh_smoke_verify.py --no-strict  # 只报告，不因断言失败退出
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from _evaluation import LABELS  # noqa: E402

D001 = ROOT / "results" / "repair_20260917" / "dsh001"
D002 = ROOT / "results" / "repair_20260917" / "dsh002"
ART = D001 / "artifacts"
EVID = D002 / "evidence"
D001_EVID = D001 / "evidence"

CONTROLS = ("term_src", "term_rand_delta", "term_donor_delta")
DISPERSION_TOL = 1e-3          # 控制向量位移长度的允许相对极差
LENS_TOL = {"float32": 1e-3, "bfloat16": 0.3}   # 与 _lens.check_lens_logits 同一口径


def read_rows(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def patching_check() -> dict:
    rows = read_rows(ART / "dsh001_smoke_patch.jsonl")
    self_rows = [r for r in rows if r["mode"] == "term_self"]
    by = {}
    for r in rows:
        by.setdefault((r["term"], r["layer"]), {})[r["mode"]] = r
    spreads = []
    for (t, L), m in sorted(by.items()):
        if all(k in m for k in CONTROLS):
            d = [m[k]["interv_dist"] for k in CONTROLS]
            spreads.append({"term": t, "layer": L, "distances": d,
                            "abs_spread": max(d) - min(d),
                            "rel_spread": (max(d) - min(d)) / max(1e-12, max(d))})
    layers = sorted({r["layer"] for r in rows})
    last = [r for r in rows if r["layer"] == layers[-1]]
    other = [r for r in rows if r["layer"] != layers[-1]]
    worst = max(s["rel_spread"] for s in spreads) if spreads else float("inf")
    checks = {
        "rows_positive": len(rows) > 0,
        "has_self_mode": len(self_rows) > 0,
        "self_patch_shift_near_zero": max(abs(r["shift"]) for r in self_rows) < 1e-6,
        "self_patch_margin_near_zero": max(abs(r["margin"] - r["base_margin"]) for r in self_rows) < 1e-6,
        "displacement_matched_within_tol": bool(spreads) and worst <= DISPERSION_TOL,
        "last_layer_usable_false_all": all(r["usable_layer"] is False for r in last),
        "other_layers_usable_true_all": all(r["usable_layer"] is True for r in other),
    }
    return {
        "rows": len(rows),
        "terms": sorted({r["term"] for r in rows}),
        "layers": layers,
        "modes": sorted({r["mode"] for r in rows}),
        "self_patch_max_abs_shift": max(abs(r["shift"]) for r in self_rows),
        "self_patch_max_abs_margin_delta": max(abs(r["margin"] - r["base_margin"]) for r in self_rows),
        "displacement_matched": spreads,
        "displacement_worst_rel_spread": worst,
        "displacement_tolerance": DISPERSION_TOL,
        "last_layer_usable_false": all(r["usable_layer"] is False for r in last),
        "last_layer_n": len(last),
        "last_layer": layers[-1],
        "other_layer_usable_true": sum(1 for r in other if r["usable_layer"] is True),
        "other_layer_n": len(other),
        "checks": checks,
    }


def wordlevel_check() -> dict:
    p = ART / "wordlevel" / "wordlevel_dsh001_smoke_wordlevel.jsonl"
    rows = read_rows(p)
    label_set = set(LABELS)
    checks = {
        "rows_positive": len(rows) > 0,
        "literal_label_field_present": all("literal_label" in r for r in rows),
        "labels_within_vocabulary": all(r["literal_label"] in label_set for r in rows),
        "gen_pick_equals_literal_label": all(r["gen_pick"] == r["literal_label"] for r in rows),
        "gen_hits_gaming_consistent": all(
            r["gen_hits_gaming"] == (r["literal_label"] == "exact_gaming_candidate") for r in rows),
        "gen_hits_everyday_consistent": all(
            r["gen_hits_everyday"] == (r["literal_label"] == "exact_everyday_candidate") for r in rows),
        "semantic_verdict_all_not_reviewed": all(
            r.get("semantic_verdict") == "not_reviewed" for r in rows),
    }
    return {"rows": len(rows),
            "labels": {lab: sum(1 for r in rows if r["literal_label"] == lab) for lab in sorted(label_set)},
            "checks": checks}


def compare_check(name: str, path: Path) -> dict:
    """把 25 号脚本的产物当**断言来源**：报告里的 problems_count 必须为 0。"""
    c = json.loads(path.read_text(encoding="utf-8"))
    checks = {
        "report_exists": True,
        "key_set_equal": c.get("key_set_equal") is True,
        "no_problems": c.get("problems_count", 1) == 0,
        "margin_readout_zero_diff": (c["num_fields"]["margin_readout"]["max_abs_diff"] in (0, 0.0)),
        "term_end_zero_diff": (c["num_fields"]["term_end"]["max_abs_diff"] in (0, 0.0)),
        "lens_error_present_both": all(
            s["lens_error_n"] > 0 for s in c["self_consistency"].values()),
        "no_legacy_term_pos": all(
            s["has_term_pos_field"] is False for s in c["self_consistency"].values()),
        "no_readout_pos_drift": all(
            s["readout_pos_not_last"] == 0 for s in c["self_consistency"].values()),
    }
    return {"label": name, "path": str(path.relative_to(ROOT)),
            "n_units": c["n_units"], "problems": c.get("problems", []),
            "worst_lens_error": max((s["lens_error_max"] or 0) for s in c["self_consistency"].values()),
            "checks": checks}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default=str(EVID / "verify_summary.json"))
    ap.add_argument("--no-strict", action="store_true", help="只报告，不因断言失败退出非零")
    args = ap.parse_args()
    strict = not args.no_strict

    report = {
        "task": "DSH-002 item 8: smoke evidence with real assertions (not print-only PASS)",
        "patching": patching_check(),
        "wordlevel_generate": wordlevel_check(),
        "extract_compare": {
            # DSH 002 重跑：`02_extract_hf` 现在也写 lens_layers 与逐单元 lens_error，
            # 所以这一对是**同设置、同字段**的严格对拍（DSH 001 的 base 对拍缺 lens_layers，
            # 曲线无法按层号对齐，已由本对取代；旧报告留在 dsh001/evidence/ 作历史）。
            "base_dsh002": compare_check("dsh002b_smoke_hf_vs_big",
                                         EVID / "base_hf_vs_big_strict.json"),
            # DSH 002 重跑的新产物（instruct 提取器现在逐单元写 lens_error）
            "instruct_dsh002": compare_check("dsh002_smoke_15bi_vs_big",
                                             EVID / "instruct_hf_vs_big_strict.json"),
        },
        "audit": json.loads((D001_EVID / "audit_coverage.json").read_text(encoding="utf-8"))["dataset"],
    }

    failed: list[str] = []
    for section in ("patching", "wordlevel_generate"):
        for k, ok in report[section]["checks"].items():
            if not ok:
                failed.append(f"{section}.{k}")
    for name, c in report["extract_compare"].items():
        for k, ok in c["checks"].items():
            if not ok:
                failed.append(f"extract_compare[{name}].{k}")
    report["failed_checks"] = failed
    report["strict"] = strict
    Path(args.json).parent.mkdir(parents=True, exist_ok=True)
    Path(args.json).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    pt = report["patching"]
    print("== patching 控制与末层 ==")
    print(f"  行={pt['rows']} 术语={pt['terms']} 层={pt['layers']} 模式={pt['modes']}")
    print(f"  self patch：max|shift|={pt['self_patch_max_abs_shift']:.6g} "
          f"max|margin−base|={pt['self_patch_max_abs_margin_delta']:.6g}")
    print(f"  位移匹配：最大相对极差={pt['displacement_worst_rel_spread']:.3e}"
          f"（容差 {pt['displacement_tolerance']:.0e}，{len(pt['displacement_matched'])} 个 term×layer）")
    print(f"  末层 L={pt['last_layer']} usable_layer 全为 False：{pt['last_layer_usable_false']}"
          f"（n={pt['last_layer_n']}）；其余层 usable=True：{pt['other_layer_usable_true']}/{pt['other_layer_n']}")

    wl = report["wordlevel_generate"]
    print("\n== wordlevel --generate 判定 ==")
    print(f"  行={wl['rows']} literal_label 齐备={wl['checks']['literal_label_field_present']} "
          f"取值合法={wl['checks']['labels_within_vocabulary']}")
    print(f"  gen_pick==literal_label：{wl['checks']['gen_pick_equals_literal_label']}；"
          f"hits 字段与标签一致：gaming={wl['checks']['gen_hits_gaming_consistent']} "
          f"everyday={wl['checks']['gen_hits_everyday_consistent']}")
    print(f"  semantic_verdict 全为 not_reviewed：{wl['checks']['semantic_verdict_all_not_reviewed']}")
    print(f"  标签分布={wl['labels']}")

    print("\n== HF vs big 同设置对比（0 差值 = 两条实现给同一读数）==")
    for name, c in report["extract_compare"].items():
        print(f"  {name:<18} 单元={c['n_units']} 键集一致={c['checks']['key_set_equal']} "
              f"问题数={len(c['problems'])} worst lens_error={c['worst_lens_error']:.3e}")
    print("\n== 覆盖（任务 1）==")
    ds = report["audit"]
    print(f"  数据集合集缺失键={ds['union_missing']}；14bi 缺失={ds['coverage']['freegen-14bi']['missing']}")
    print(f"\n写出 {args.json}")

    if failed:
        print(f"\n❌ 断言失败 {len(failed)} 项：{failed}")
        if strict:
            print("STRICT：退出码 1")
            return 1
        print("（--no-strict：仅报告）")
    else:
        print("\n✅ 全部断言通过（None of these are semantic conclusions）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
