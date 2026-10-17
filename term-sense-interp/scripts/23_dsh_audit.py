#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""只读现状审计（DSH 任务 001 / 第 1 项）。

**本脚本不做任何修复、不写任何结果产物**，只回答三个问题：

1. 每个自由生成文件的 (term, condition) **真实键覆盖**是多少？缺哪些键？
   （旧 HANDOFF 说 1.5B-instruct 只有 1300 条、14B-instruct 只有 300 条，
    需要用**文件本身的键集合**核对，而不是行数，也不采信旧交接的数字。）
2. literal-v2 产物与原始自由生成产物的 `gen` 字段是否**逐条一致**
   （即重判分没有连带改动原始生成文本）？两者的 SHA-256 是否稳定？
3. 数据集的候选集里有没有**跨术语重叠**（同一个中文候选挂在两个术语上、
   以及两术语的候选首 token 相同）——这些单元的读数彼此不独立，
   必须列入待人工审核，**本脚本不修改任何 gold**。

用法：
    .venv/bin/python scripts/23_dsh_audit.py                 # 全量审计
    .venv/bin/python scripts/23_dsh_audit.py --json out.json # 另存 JSON
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from _evaluation import LABELS, EVALUATION_VERSION  # noqa: E402
from _readout import first_token_id, resolve_model_path  # noqa: E402

DATASET = ROOT / "data" / "processed" / "dataset.jsonl"
ANALYSIS = ROOT / "results" / "analysis"
REPAIR = ROOT / "results" / "repair_20260917"
EXCLUDE = {"burst", "push", "flash", "skip", "tempo", "drop", "lock", "life"}
DEFAULT_TAGS = ["freegen-05b", "freegen-05bi", "freegen-15b", "freegen-15bi",
                "freegen-14b", "freegen-14bi"]
# 这些产物的原始 design 不是 literal-v2；只作为历史行数参考，不与新口径混用。
LEGACY_JUDGES = {"zh_cand", "en_cand", "other", "nonzh", "ambiguous", "empty", "unknown"}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def audit_freegen(tag: str, model_for_tokenizer: str | None = None) -> dict:
    raw = ANALYSIS / f"freegen_{tag}.jsonl"
    lit = REPAIR / f"freegen_{tag}.literal-v2.jsonl"
    out: dict = {"tag": tag, "raw": str(raw.relative_to(ROOT)), "literal_v2": str(lit.relative_to(ROOT))}
    if not raw.exists():
        out["error"] = "原始自由生成产物不存在"
        return out
    rows = read_jsonl(raw)
    keys = [(r["term"], r["condition"]) for r in rows]
    out["exists"] = True
    out["lines"] = len(rows)
    out["unique_keys"] = len(set(keys))
    out["duplicate_lines"] = len(keys) - len(set(keys))
    conds = defaultdict(int)
    for r in rows:
        conds[r["condition"]] += 1
    out["by_condition"] = dict(sorted(conds.items()))
    out["sha256"] = sha256(raw)
    judges = defaultdict(int)
    for r in rows:
        judges[r.get("judge")] += 1
    out["judge_counts_raw"] = dict(sorted(judges.items(), key=lambda kv: str(kv[0])))
    out["raw_judge_is_legacy_design"] = any(j in LEGACY_JUDGES for j in judges)

    if lit.exists():
        lrows = read_jsonl(lit)
        lkeys = [(r["term"], r["condition"]) for r in lrows]
        out["literal_v2_lines"] = len(lrows)
        out["literal_v2_sha256"] = sha256(lit)
        out["literal_v2_key_set_equals_raw"] = set(lkeys) == set(keys)
        by_key = {(r["term"], r["condition"]): r for r in rows}
        mismatch = [k for k in lkeys if k in by_key and lrows[lkeys.index(k)].get("gen") != by_key[k].get("gen")]
        out["gen_text_mismatch_vs_raw"] = len(mismatch)
        out["literal_v2_versions"] = sorted({r.get("evaluation_version") for r in lrows})
        lj = defaultdict(int)
        for r in lrows:
            lj[r.get("literal_label")] += 1
        out["literal_label_counts"] = dict(sorted(lj.items()))
    else:
        out["literal_v2_missing"] = True
    return out


def dataset_expected(tags: list[str]) -> dict:
    ds = read_jsonl(DATASET)
    all_keys = {(r["term"], r["condition"]) for r in ds}
    no_excl = {k for k in all_keys if k[0] not in EXCLUDE}
    conds = defaultdict(set)
    for t, c in no_excl:
        conds[t].add(c)
    out = {
        "dataset_units": len(ds),
        "dataset_unique_keys": len(all_keys),
        "dataset_sha256": sha256(DATASET),
        "units_excluding_EXCLUDE_terms": len(no_excl),
        "conditions": {c: len({k for k in all_keys if k[1] == c}) for c in sorted({k[1] for k in all_keys})},
    }
    cov = {}
    per_tag_missing = {}
    union = set()
    for tag in tags:
        p = ANALYSIS / f"freegen_{tag}.jsonl"
        if not p.exists():
            per_tag_missing[tag] = {"missing_file": True, "missing_keys": sorted(no_excl)}
            continue
        rows = read_jsonl(p)
        have = {(r["term"], r["condition"]) for r in rows}
        union |= have
        missing = sorted(no_excl - have)
        extra = sorted(have - all_keys)
        cov[tag] = {
            "lines": len(rows), "unique_keys": len(have),
            "missing": len(missing), "extra_keys_not_in_dataset": len(extra),
            "missing_keys": [{"term": t, "condition": c} for t, c in missing],
            "extra_keys": [{"term": t, "condition": c} for t, c in extra],
        }
    out["coverage"] = cov
    out["missing_file_tags"] = per_tag_missing
    out["union_covered"] = len(union & no_excl)
    out["union_missing"] = len(no_excl - union)
    out["union_missing_keys"] = [{"term": t, "condition": c} for t, c in sorted(no_excl - union)]
    return out


def candidate_overlap(model_path: str | None) -> dict:
    """数据集层面的候选重叠体检（不动 gold，只列清单）。"""
    ds = read_jsonl(DATASET)
    seen: dict[tuple[str, str, str], int] = defaultdict(int)
    for r in ds:
        seen[(r["term"], r["cand_everyday"], r["cand_gaming"])] += 1
    by_gaming = defaultdict(list)
    by_everyday = defaultdict(list)
    for (t, e, g) in seen:
        by_gaming[g].append((t, e))
        by_everyday[e].append((t, g))
    same_gaming = {g: sorted(v) for g, v in by_gaming.items() if len(v) > 1}
    everyday_collides_other_gaming = {
        e: sorted(v) for e, v in by_everyday.items()
        if len(v) > 1 or any(g == e for _, g in v)
    }
    res = {
        "shared_gaming_candidate": same_gaming,
        "shared_everyday_candidate": everyday_collides_other_gaming,
    }
    if model_path:
        model_path = resolve_model_path(model_path)
    if model_path and Path(model_path).exists():
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained(resolve_model_path(model_path), local_files_only=True)
        first = {}
        for (t, e, g) in sorted(seen):
            ei, _ = first_token_id(tok, e)
            gi, _ = first_token_id(tok, g)
            first[t] = {"cand_everyday": e, "cand_gaming": g,
                        "first_everyday": ei, "first_gaming": gi}
        # 跨术语：A 的日常首 token == B 的游戏首 token → 两边读数不独立
        gfirst = defaultdict(list)
        efirst = defaultdict(list)
        for t, v in first.items():
            gfirst[v["first_gaming"]].append(t)
            efirst[v["first_everyday"]].append(t)
        cross = []
        for tokid, terms_g in sorted(gfirst.items(), key=lambda kv: str(kv[0])):
            terms_e = efirst.get(tokid, [])
            if terms_e and terms_g:
                cross.append({"first_token_id": tokid,
                              "as_gaming_candidate_of": sorted(terms_g),
                              "as_everyday_candidate_of": sorted(terms_e),
                              "decoded": tok.decode([tokid]) if tokid is not None else None})
        res["cross_term_same_first_token"] = cross
        res["tokenizer"] = str(resolve_model_path(model_path))
        res["per_term_first_token"] = first
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tags", nargs="*", default=DEFAULT_TAGS)
    ap.add_argument("--tokenizer-model", default=resolve_model_path("Qwen2.5-0.5B"),
                    help="用于首 token 体检的本地分词器（默认 0.5B，禁下载）")
    ap.add_argument("--json", default="")
    args = ap.parse_args()

    report = {
        "audit_version": "dsh001-audit-v1",
        "evaluation_version": EVALUATION_VERSION,
        "labels": LABELS,
        "freegen": [audit_freegen(t) for t in args.tags],
        "dataset": dataset_expected(args.tags),
        "candidates": candidate_overlap(args.tokenizer_model),
    }

    print("=" * 78)
    print("1) 自由生成键覆盖（以文件内 (term, condition) 键集合为准，不看行数）")
    print("=" * 78)
    for f in report["freegen"]:
        if f.get("error"):
            print(f"  {f['tag']:<14} ❌ {f['error']}")
            continue
        print(f"  {f['tag']:<14} 行={f['lines']:<5} 唯一键={f['unique_keys']:<5} "
              f"重复行={f['duplicate_lines']} literal-v2={'有' if f.get('literal_v2_lines') else '无'}"
              f" 原始judge为旧设计={f['raw_judge_is_legacy_design']}")
        if f.get("literal_v2_lines"):
            print(f"       literal-v2 行={f['literal_v2_lines']} 键集与原始一致={f['literal_v2_key_set_equals_raw']} "
                  f"gen 文本不一致={f['gen_text_mismatch_vs_raw']} 版本={f['literal_v2_versions']}")
            print(f"       标签分布={f['literal_label_counts']}")
    print(f"\n  数据集：单元={report['dataset']['dataset_units']} "
          f"唯一键={report['dataset']['dataset_unique_keys']} "
          f"非排除术语单元={report['dataset']['units_excluding_EXCLUDE_terms']}")
    print(f"  数据集合集缺失键={report['dataset']['union_missing']}")

    for tag, c in report["dataset"]["coverage"].items():
        mark = "✅" if c["missing"] == 0 else "🟡"
        print(f"  {mark} {tag:<14} 缺失键={c['missing']:<5} 多余键={c['extra_keys_not_in_dataset']}")
        if c["missing"] and c["missing"] <= 12:
            print(f"       缺：{[(m['term'], m['condition']) for m in c['missing_keys']]}")

    print("\n" + "=" * 78)
    print("2) 候选重叠（不动 gold，仅列待人工审核）")
    print("=" * 78)
    for g, lst in report["candidates"]["shared_gaming_candidate"].items():
        print(f"  同一游戏候选 {g!r} 挂在：{lst}")
    for e, lst in report["candidates"]["shared_everyday_candidate"].items():
        print(f"  同一日常候选 {e!r} 挂在：{lst}")
    cross = report["candidates"].get("cross_term_same_first_token", [])
    print(f"  跨术语首 token 相同：{len(cross)} 组")
    for c in cross:
        print(f"    首token={c['decoded']!r}（{c['first_token_id']}）："
              f"作为游戏候选={c['as_gaming_candidate_of']} 作为日常候选={c['as_everyday_candidate_of']}")

    if args.json:
        Path(args.json).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\n写出 {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
