#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""DSH 004 收尾验收：只读校验（不加载模型、不写项目数据）。

三件事：

A. **27 个 DSH 轮次起始原始文件**：与 DSH 001 存证的 `hashes_round_start.txt`
   逐条重算 SHA-256；任一不同 → 退出码 2。
B. **更早 `repair-backup/before.json` 的 47 个 raw 文件**：逐条重算。
   预期（按 DSH-TASK-004 第 2 条）：只有 `results/analysis/freegen_freegen-15bi.jsonl`
   与早期快照不同（现 1653 条）——这是**时间快照差异**，不臆断改动者、不宣称全部 47 个未变。
   除该文件外出现差异 → 退出码 3。报告里同时记录 mtime / 行数 / 唯一键数。
C. **1653 分解**：只读 `data/processed/dataset.jsonl` 重算
   非排除术语数 × 7 + 非排除 cond7 数，必须 = 216×7 + 141 = 1653
   （并记录错误的 224×7+85 只是数值巧合）→ 不符退出码 4。

用法：
    .venv/bin/python scripts/31_dsh_verify_final.py \
        --json results/repair_20260917/dsh004/evidence/final_readonly_check.json
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKUP_BEFORE = Path(
    "/home/researcher/Documents/Codex/2026-09-17/new-chat/work/repair-backup/before.json"
)
ROUND_START = ROOT / "results/repair_20260917/dsh001/evidence/hashes_round_start.txt"
DATASET = ROOT / "data/processed/dataset.jsonl"
EXCLUDE = {"burst", "push", "flash", "skip", "tempo", "drop", "lock", "life"}

# 早期快照后唯一被允许不同的 raw 文件（时间快照差异；见 DSH-TASK-004 第 2 条）
ALLOWED_RAW_DIFF = {"results/analysis/freegen_freegen-15bi.jsonl"}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def describe_jsonl(path: Path) -> dict:
    """行数 + (term, condition) 唯一键数（只读）。"""
    try:
        rows = read_jsonl(path)
    except Exception as exc:  # noqa: BLE001 - 报告里如实写原因
        return {"read_error": f"{type(exc).__name__}: {exc}"}
    keys = {(r.get("term"), r.get("condition")) for r in rows}
    return {"lines": len(rows), "unique_keys": len(keys)}


def check_round_start() -> tuple[list[dict], list[str], list[str]]:
    expected: dict[str, str] = {}
    for line in ROUND_START.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        digest, rel = line.split(None, 1)
        expected[rel.strip()] = digest
    rows, mismatched, missing = [], [], []
    for rel, digest in expected.items():
        p = ROOT / rel
        if not p.exists():
            missing.append(rel)
            rows.append({"path": rel, "status": "missing"})
            continue
        now = sha256_file(p)
        ok = now == digest
        if not ok:
            mismatched.append(rel)
        rows.append({"path": rel, "status": "unchanged" if ok else "CHANGED",
                     "expected": digest, "actual": now})
    return rows, mismatched, missing


def check_before_snapshot() -> tuple[dict, list[str]]:
    data = json.loads(BACKUP_BEFORE.read_text(encoding="utf-8"))
    raw: dict[str, str] = data["raw"]
    rows, unexpected = [], []
    for rel, digest in raw.items():
        p = ROOT / rel
        row: dict = {"path": rel, "snapshot_sha256": digest}
        if not p.exists():
            row["status"] = "missing"
            unexpected.append(rel)
            rows.append(row)
            continue
        st = p.stat()
        row["mtime"] = datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).astimezone().isoformat(timespec="seconds")
        row["size"] = st.st_size
        now = sha256_file(p)
        row["current_sha256"] = now
        row["status"] = "unchanged" if now == digest else "CHANGED"
        if p.suffix == ".jsonl":
            row.update(describe_jsonl(p))
        if now != digest and rel not in ALLOWED_RAW_DIFF:
            unexpected.append(rel)
        rows.append(row)
    return {
        "snapshot_utc": data.get("utc"),
        "n_raw": len(raw),
        "changed": [r["path"] for r in rows if r["status"] == "CHANGED"],
        "allowed_changed": sorted(ALLOWED_RAW_DIFF),
        "unexpected_changed": unexpected,
        "files": rows,
    }, unexpected


def check_decomposition() -> dict:
    rows = read_jsonl(DATASET)
    keys = {(r["term"], r["condition"]) for r in rows}
    terms = sorted({t for t, _ in keys})
    nonexc = [t for t in terms if t not in EXCLUDE]
    nonexc_units = {(t, c) for t, c in keys if t not in EXCLUDE}
    regular = {(t, c) for t, c in nonexc_units if not c.startswith("cond7")}
    cond7 = {(t, c) for t, c in nonexc_units if c.startswith("cond7")}
    all_cond7 = collections.Counter(c for _, c in keys if c.startswith("cond7"))
    check = {
        "total_units": len(keys),
        "terms_all": len(terms),
        "terms_non_excluded": len(nonexc),
        "non_excluded_units": len(nonexc_units),
        "non_excluded_regular_units": len(regular),
        "non_excluded_cond7_units": len(cond7),
        "all_cond7_units": sum(all_cond7.values()),
        "correct_decomposition": f"{len(nonexc)}x7+{len(cond7)}={len(nonexc) * 7 + len(cond7)}",
        "old_decomposition_numeric_coincidence": "224x7+85=1653 (both factors wrong)",
        "correct_is_1653": len(nonexc) * 7 + len(cond7) == len(nonexc_units) == 1653,
    }
    return check


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", type=Path, default=None)
    args = ap.parse_args()

    report: dict = {
        "script": "scripts/31_dsh_verify_final.py",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "mode": "read-only (no model weights loaded, no project data written)",
        "exit_codes": {"all_ok": 0, "round_start_changed": 2,
                       "before_snapshot_unexpected_change": 3, "decomposition_mismatch": 4},
    }

    rows, mismatched, missing = check_round_start()
    report["A_round_start_27"] = {
        "manifest": str(ROUND_START.relative_to(ROOT)),
        "n": len(rows), "unchanged": sum(r["status"] == "unchanged" for r in rows),
        "mismatched": mismatched, "missing": missing, "files": rows,
    }
    print(f"[A] 27 个轮次起始文件: unchanged="
          f"{sum(r['status'] == 'unchanged' for r in rows)}/{len(rows)} "
          f"mismatched={mismatched} missing={missing}")

    if not BACKUP_BEFORE.exists():
        report["B_before_snapshot_47"] = {"error": f"缺少只读备份 {BACKUP_BEFORE}"}
        print(f"[B] 缺少备份 {BACKUP_BEFORE}")
        _, unexpected = {}, ["<backup-missing>"]
    else:
        before, unexpected = check_before_snapshot()
        report["B_before_snapshot_47"] = before
        print(f"[B] before.json raw={before['n_raw']} changed={before['changed']} "
              f"unexpected={before['unexpected_changed']}")

    dec = check_decomposition()
    report["C_decomposition_1653"] = dec
    print(f"[C] {dec['correct_decomposition']} correct={dec['correct_is_1653']}")

    code = 0
    if mismatched or missing:
        code = 2
    elif unexpected:
        code = 3
    elif not dec["correct_is_1653"]:
        code = 4
    report["result"] = "ALL READ-ONLY CHECKS PASSED" if code == 0 else f"FAILED code={code}"
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                             encoding="utf-8")
        print(f"[report] {args.json}")
    print(report["result"])
    return code


if __name__ == "__main__":
    sys.exit(main())
