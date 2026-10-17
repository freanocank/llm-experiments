#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""DSH 002 第 8 项：**能失败的检查**（不是只打印 PASS）。

任务书要求：所有新增脚本与比较脚本，"比较失败必须退出非零"，
并为本轮的必要缺失输入留下检查证据。本脚本把这一条做成可执行的门禁：

1. 原始/历史 27 个文件 SHA-256 与 DSH 001 存证的 `hashes_round_start.txt` **逐条比对**，
   任何一个不同 → 退出码 2；
2. 冻结输入（1353 个缺失单元）**逐条重算**：行数、唯一键、与旧结果互斥、
   并集=应有全集、SHA-256 与 `.meta.json` 相符 → 任一不符退出码 3；
3. 本轮文档里引用的关键数字与 `claim_recheck.json` **逐条比对**
   （15b 的 needs_review=690、效应量 3.7818、比值 0.6707、cond6 两候选 149/149 等）
   → 任一不符退出码 4；
4. `results/analysis/freegen_freegen-14bi.jsonl` **仍然没有** `.run.json`
   （即"必须换新 tag"这个前提没有被谁偷偷改掉）→ 不符退出码 5。

只有 1–4 全部通过才返回 0，并打印 `ALL CHECKS PASSED`。

用法：
    .venv/bin/python scripts/29_dsh_verify_round.py \\
        --json results/repair_20260917/dsh002/evidence/round_verify.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

D001 = ROOT / "results/repair_20260917/dsh001"
D002 = ROOT / "results/repair_20260917/dsh002"
BASELINE_HASHES = D001 / "evidence/hashes_round_start.txt"
FROZEN = D002 / "frozen/dataset_freegen-14bi-missing1353-v1.jsonl"
FROZEN_META = D002 / "frozen/dataset_freegen-14bi-missing1353-v1.meta.json"
MISSING_REPORT = D002 / "evidence/missing_dataset_report.json"
CLAIM_RECHECK = D002 / "evidence/claim_recheck.json"
DATASET = ROOT / "data/processed/dataset.jsonl"
OLD_14BI = ROOT / "results/analysis/freegen_freegen-14bi.jsonl"
EXCLUDE = {"burst", "push", "flash", "skip", "tempo", "drop", "lock", "life"}


class Failure(RuntimeError):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def check_original_hashes() -> dict:
    if not BASELINE_HASHES.exists():
        raise Failure(2, f"缺少 DSH 001 的原始哈希存证：{BASELINE_HASHES}")
    expected, bad, missing = {}, [], []
    for line in BASELINE_HASHES.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, rel = line.split(None, 1)
        expected[rel.strip()] = digest
    for rel, digest in expected.items():
        p = ROOT / rel
        if not p.exists():
            missing.append(rel)
            continue
        if sha256_file(p) != digest:
            bad.append(rel)
    if bad or missing:
        raise Failure(2, f"原始/历史文件被改动：changed={bad} missing={missing}")
    return {"n_files": len(expected), "status": "unchanged"}


def check_frozen_input() -> dict:
    for p in (FROZEN, FROZEN_META, MISSING_REPORT):
        if not p.exists():
            raise Failure(3, f"缺少冻结输入或其证据：{p}")
    meta = json.loads(FROZEN_META.read_text(encoding="utf-8"))
    report = json.loads(MISSING_REPORT.read_text(encoding="utf-8"))
    frozen = read_jsonl(FROZEN)
    keys = [(r["term"], r["condition"]) for r in frozen]
    dataset = read_jsonl(DATASET)
    ds_keys = [(r["term"], r["condition"]) for r in dataset]
    expected = {k for k in ds_keys if k[0] not in EXCLUDE}
    old = read_jsonl(OLD_14BI)
    old_keys = {(r["term"], r["condition"]) for r in old}

    checks = {
        "rows_1353": len(frozen) == 1353,
        "unique_keys": len(set(keys)) == len(keys),
        "mutually_exclusive_with_old": not (set(keys) & old_keys),
        "union_equals_expected": (set(keys) | old_keys) == expected,
        "expected_1653": len(expected) == 1653,
        "old_300": len(old_keys) == 300,
        "frozen_sha256_matches_meta": sha256_file(FROZEN) == meta["frozen_file_sha256"],
        "dataset_sha256_matches_report": report["hashes"]["dataset_sha256"] == sha256_file(DATASET),
        "old_result_sha256_matches_report": report["hashes"]["old_result_sha256"] == sha256_file(OLD_14BI),
        "no_excluded_terms": all(t not in EXCLUDE for t, _ in keys),
        "all_reported_checks_true": all(report["checks"].values()),
    }
    failed = [k for k, ok in checks.items() if not ok]
    if failed:
        raise Failure(3, f"冻结输入检查失败：{failed}")
    return {"checks": checks, "rows": len(frozen), "status": "ok"}


def check_documented_numbers() -> dict:
    if not CLAIM_RECHECK.exists():
        raise Failure(4, f"缺少数字复核证据：{CLAIM_RECHECK}")
    r = json.loads(CLAIM_RECHECK.read_text(encoding="utf-8"))
    b, c, d = r["B_literal_distribution_15b"], r["C_item_variance"], r["D_cond6_vs_cond7"]
    # 这些常量就是 notes/16 正文里写出来的数；改了文档不改这里，门禁就会失败。
    checks = {
        "15b_n_1653": b["n"] == 1653,
        "15b_labels_sum_to_n": b["arithmetic_check"]["equals_n"],
        "15b_needs_review_690": b["labels"]["needs_review"] == 690,
        "15b_exact_everyday_650": b["labels"]["exact_everyday_candidate"] == 650,
        "15b_exact_gaming_249": b["labels"]["exact_gaming_candidate"] == 249,
        "15b_no_chinese_64": b["labels"]["no_chinese"] == 64,
        "15b_needs_review_pct_41_7": abs(b["needs_review"]["pct"] - 41.7) < 0.05,
        "15b_exact_any_899": b["exact_either_candidate"]["n"] == 899,
        "item_n_79": c["n_terms"] == 79,
        "item_effect_3_7818": abs(c["merged_effect_correct"] - 3.7818) < 5e-4,
        "item_old_effect_1_8909": abs(c["old_effect_double_divided"] - 1.8909) < 5e-4,
        "item_ratio_0_6707": abs(c["ratio_correct"] - 0.6707) < 5e-4,
        "item_old_ratio_1_3414": abs(c["ratio_with_old_effect"] - 1.3414) < 5e-4,
        "item_toy_5_not_2_5": c["toy"]["merged_mean"] == 5 and c["toy"]["old_double_divided"] == 2.5,
        "cond_pairs_149": d["n_pairs"] == 149,
        "cond6_both_candidates_149": d["cond6_contains_both_candidates"] == 149,
        "cond7_neither_candidate_149": d["cond7_contains_neither_candidate"] == 149,
        "cond6_not_longer": d["cond6_shorter_n"] > d["cond6_longer_n"],
        "cond7_first_token_any_29": d["first_token"].get("available") is True
                                    and d["first_token"]["cond7_contains_any_first_token"] == 29,
    }
    failed = [k for k, ok in checks.items() if not ok]
    if failed:
        raise Failure(4, f"文档引用的数字与重算结果不符：{failed}")
    return {"checks": checks, "status": "ok"}


def check_old_tag_still_unresumable() -> dict:
    manifest = OLD_14BI.with_suffix(".run.json")
    if manifest.exists():
        raise Failure(5, f"旧产物突然有了运行指纹，本轮的'必须换新 tag'前提不成立：{manifest}")
    if not OLD_14BI.exists():
        raise Failure(5, f"旧产物不存在，无法核验前提：{OLD_14BI}")
    return {"old_result_rows": len(read_jsonl(OLD_14BI)), "has_manifest": False, "status": "ok"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default="")
    args = ap.parse_args()
    report = {"task": "DSH-002 item 8: failures must exit non-zero"}
    exit_code = 0
    for name, fn, code in (("original_hashes", check_original_hashes, 2),
                           ("frozen_input", check_frozen_input, 3),
                           ("documented_numbers", check_documented_numbers, 4),
                           ("old_tag_unresumable", check_old_tag_still_unresumable, 5)):
        try:
            report[name] = fn()
            print(f"  ✅ {name}: {report[name]['status']}")
        except Failure as exc:
            report[name] = {"status": "FAILED", "error": str(exc), "exit_code": exc.code}
            print(f"  ❌ {name}: {exc}")
            exit_code = exc.code
        except Exception as exc:   # 未预料的异常也是失败，绝不吞掉
            report[name] = {"status": "ERROR", "error": f"{type(exc).__name__}: {exc}", "exit_code": 9}
            print(f"  ❌ {name}: {type(exc).__name__}: {exc}")
            exit_code = 9

    report["exit_code"] = exit_code
    if args.json:
        Path(args.json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\n写出 {args.json}")
    if exit_code == 0:
        print("\nALL CHECKS PASSED")
    else:
        print(f"\nCHECKS FAILED (exit {exit_code})")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
