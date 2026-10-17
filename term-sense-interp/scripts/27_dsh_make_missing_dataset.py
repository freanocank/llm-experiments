#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""DSH 002 / 第 1 项：为"只缺的那部分单元"冻结一份新输入（**只准备，不跑模型**）。

## 为什么需要这个脚本

旧交接（`HANDOFF.md` 14:50 版）写着"`freegen-14bi` 会自动断点续跑，还差 1353 条"。
这句话**不成立**，有两个独立原因：

1. `results/analysis/freegen_freegen-14bi.jsonl` 是**历史产物，没有 `.run.json` 指纹**；
   `_run_guard.prepare_run` 的规则是"输出已存在但没有指纹 → 直接拒绝"，不会静默追加
   （见 `scripts/_run_guard.py:70-71`）。
2. 即使有指纹，**同一 tag 续跑也会把新结果混进老文件**，而老文件里的 300 行来自
   未验证的历史运行（换了脚本/参数/版本都不留痕）。本轮纪律是"新旧分开"。

正确做法：**新 tag + 只含缺失单元的新数据集**。本脚本把这件事做成可复核的一步：

- 读冻结数据集 `data/processed/dataset.jsonl`（**只读，不改写**）；
- 读历史 `freegen-14bi` 产物，取出它**已有**的 `(term, condition)` 键；
- 差集 = 缺失单元，写成新的冻结输入文件（记录逐字节来自原数据集）；
- 同时写出证据 JSON：源数据/旧结果 SHA-256、排除项、唯一键集合、
  互斥（missing ∩ present = ∅）、并集（missing ∪ present = 应有全集的检查）。

## 不做什么

- **不跑 14B**、不加载任何模型、不合并、不写回 `results/analysis/freegen_*.jsonl`；
- 不生成假结果、不复制老行来"补数"；产物只有输入文件 + 证据。

## 用法

    .venv/bin/python scripts/27_dsh_make_missing_dataset.py \\
        --tag freegen-14bi-missing1353-v1 \\
        --out-dir results/repair_20260917/dsh002/frozen \\
        --json results/repair_20260917/dsh002/evidence/missing_dataset_report.json

产物：
    <out-dir>/dataset_freegen-14bi-missing1353-v1.jsonl   新输入（缺失单元）
    <out-dir>/dataset_freegen-14bi-missing1353-v1.meta.json 输入自身指纹
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

DATASET = ROOT / "data" / "processed" / "dataset.jsonl"
EXCLUDE = {"burst", "push", "flash", "skip", "tempo", "drop", "lock", "life"}
KEY_FIELDS = ("term", "condition")
# 记录级指纹里必须钉住的字段：输入文本、两个候选、以及分析要用的分层字段。
# 少钉一个，改数据集就可能悄悄改变运行含义。
IDENTITY_FIELDS = ("term", "condition", "prompt", "cand_everyday", "cand_gaming",
                   "shift_type", "genre", "zh_first_char_distinct")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def key_of(rec: dict) -> tuple:
    return tuple(rec[f] for f in KEY_FIELDS)


def keyset_digest(keys) -> str:
    """键集合的稳定指纹：排序后逐键 join，给"缺的到底是哪一批"留一个可核对的值。"""
    payload = "\n".join(f"{t}\t{c}" for t, c in sorted(keys))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True, help="新 tag（会出现在数据集文件名里，必须与运行 tag 一致）")
    ap.add_argument("--old-result", default=str(ROOT / "results/analysis/freegen_freegen-14bi.jsonl"),
                    help="历史产物（只读，用来取已有键）")
    ap.add_argument("--dataset", default=str(DATASET))
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--json", required=True)
    args = ap.parse_args()

    dataset_path, old_path = Path(args.dataset), Path(args.old_result)
    out_dir, json_path = Path(args.out_dir), Path(args.json)
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path.parent.mkdir(parents=True, exist_ok=True)

    records = read_jsonl(dataset_path)
    all_keys = [key_of(r) for r in records]
    if len(all_keys) != len(set(all_keys)):
        raise ValueError("数据集含重复 (term, condition) 键，拒绝冻结输入。")
    expected = {k for k in all_keys if k[0] not in EXCLUDE}

    old_rows = read_jsonl(old_path)
    old_keys_raw = [key_of(r) for r in old_rows]
    if len(old_keys_raw) != len(set(old_keys_raw)):
        raise ValueError(f"历史产物含重复键：{old_path}")
    old_keys = set(old_keys_raw)
    unknown = old_keys - set(all_keys)
    if unknown:
        raise ValueError(f"历史产物含数据集里不存在的键：{sorted(unknown)[:5]}")

    missing = sorted(expected - old_keys)
    if not missing:
        raise ValueError("没有缺失单元：该产物已覆盖全部应有键，不需要新数据集。")

    by_key = {key_of(r): r for r in records}
    frozen = [by_key[k] for k in missing]
    # 互斥 / 并集 / 唯一性检查——这三条是"这份输入正好等于缺口"的全部内容。
    checks = {
        "frozen_unique_keys": len(set(key_of(r) for r in frozen)) == len(frozen),
        "mutually_exclusive_with_old": not (set(key_of(r) for r in frozen) & old_keys),
        "union_equals_expected": (set(key_of(r) for r in frozen) | old_keys) == expected,
        "old_is_subset_of_expected": old_keys <= expected,
        "frozen_is_subset_of_expected": set(key_of(r) for r in frozen) <= expected,
        "no_excluded_terms_in_frozen": all(r["term"] not in EXCLUDE for r in frozen),
    }
    failed = [k for k, ok in checks.items() if not ok]
    if failed:
        raise ValueError(f"一致性检查未通过：{failed}")

    # 记录级指纹：只钉 IDENTITY_FIELDS，顺序按缺失键排序，保证可复现。
    identity_payload = [{f: r[f] for f in IDENTITY_FIELDS} for r in frozen]
    records_digest = hashlib.sha256(
        json.dumps(identity_payload, ensure_ascii=False, sort_keys=True,
                   separators=(",", ":")).encode("utf-8")).hexdigest()

    stem = f"dataset_{args.tag}"
    out_file = out_dir / f"{stem}.jsonl"
    text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in frozen)
    out_file.write_text(text, encoding="utf-8")
    meta = {
        "tag": args.tag,
        "purpose": "historical freegen_14bi is missing these units; run as a NEW tag, do not merge into the old file",
        "records": len(frozen),
        "key_fields": list(KEY_FIELDS),
        "identity_fields": list(IDENTITY_FIELDS),
        "records_sha256": records_digest,
        "missing_keys_sha256": keyset_digest(missing),
        "source_dataset": str(dataset_path.relative_to(ROOT)),
        "source_dataset_sha256": sha256_file(dataset_path),
        "source_dataset_rows": len(records),
        "old_result": str(old_path.relative_to(ROOT)),
        "old_result_sha256": sha256_file(old_path),
        "old_result_rows": len(old_rows),
        "excluded_terms": sorted(EXCLUDE),
        "expected_units": len(expected),
        "frozen_file": str(out_file.relative_to(ROOT)),
        "frozen_file_sha256": sha256_file(out_file),
        "produced_utc": __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc).isoformat(),
        "model_not_run": True,
    }
    meta_file = out_dir / f"{stem}.meta.json"
    meta_file.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    report = {
        "task": "DSH-002 item 1: freeze the missing-unit input for the 14B-instruct freegen rerun",
        "tag": args.tag,
        "checks": checks,
        "counts": {
            "dataset_rows": len(records),
            "dataset_unique_keys": len(set(all_keys)),
            "expected_units_excluding_excluded_terms": len(expected),
            "old_result_rows": len(old_rows),
            "old_result_unique_keys": len(old_keys),
            "missing_units": len(missing),
            "frozen_rows": len(frozen),
        },
        "missing_by_condition": dict(sorted(Counter(c for _, c in missing).items())),
        "old_by_condition": dict(sorted(Counter(c for _, c in old_keys).items())),
        "expected_by_condition": dict(sorted(Counter(c for _, c in expected).items())),
        "hashes": {
            "dataset_sha256": meta["source_dataset_sha256"],
            "old_result_sha256": meta["old_result_sha256"],
            "frozen_file_sha256": meta["frozen_file_sha256"],
            "records_sha256": records_digest,
            "missing_keys_sha256": meta["missing_keys_sha256"],
        },
        "paths": {"frozen": meta["frozen_file"], "meta": str(meta_file.relative_to(ROOT)),
                  "report": str(json_path.relative_to(ROOT))},
        "excluded_terms": sorted(EXCLUDE),
        "old_result_identity": "legacy_not_verified",
        "new_result_identity": "to_be_created_by_run_guard",
    }
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"应有单元（非排除术语）= {len(expected)}")
    print(f"历史产物键       = {len(old_keys)}（identity=legacy_not_verified）")
    print(f"缺失单元         = {len(missing)}")
    print("检查：")
    for k, ok in checks.items():
        print(f"  {'✅' if ok else '❌'} {k}")
    print(f"缺失键集合指纹   = {meta['missing_keys_sha256']}")
    print(f"记录指纹         = {records_digest}")
    print(f"冻结输入         = {meta['frozen_file']}（sha256 {meta['frozen_file_sha256'][:16]}…）")
    print(f"证据             = {json_path}")
    print("\n下一步（本轮**不执行**）：用这个数据集 + 新 tag 跑 21_freegen.py；")
    print("新结果不会、也不允许写回 results/analysis/freegen_freegen-14bi.jsonl。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
