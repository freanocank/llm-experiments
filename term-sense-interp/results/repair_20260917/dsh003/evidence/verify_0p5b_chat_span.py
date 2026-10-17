#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""DSH-003 证据脚本：用本地 tokenizer 验证 chat 术语位定位（**不加载模型权重**）。

做三件事：
1. 对冻结数据集全部 1717 条记录，用 `models/Qwen2.5-0.5B-Instruct` 的 tokenizer
   重建 instruct prompt + chat 序列，检查：
   - 完整 inner token 序列在 chat 序列里有且仅有一处；
   - `_chat_span.resolve_chat_span` 给出 ok 的 span；
   - 偏移与**旧 first-match 实现**一致（已有正常输入不改值）；
   - 平移后 span 解码仍包含术语表层形式。
2. 打印至少 2 条真实记录的实际 span（token id + 解码 + 文本坐标），供人工复核。
3. 负向控制：在真实 token 序列上构造"无匹配 / 重复匹配 / 越界"，确认全部 fail closed。
4. 对比 DSH001 旧代码烟测产物里的 term_start/term_end（8 条），必须完全一致。
5. 可选：额外 instruct tokenizer（1.5B/7B/14B/Llama-3.2-1B-Instruct）的同项检查。

用法（在项目根目录）：
    .venv/bin/python results/repair_20260917/dsh003/evidence/verify_0p5b_chat_span.py \
        --json results/repair_20260917/dsh003/evidence/chat_span_verification.json

退出码：所有必需检查通过 = 0，否则 = 1（并把失败项写进 JSON）。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "scripts"))

from transformers import AutoTokenizer  # noqa: E402

from _chat_span import (  # noqa: E402
    STATUS_MULTIPLE_MATCHES,
    STATUS_NO_MATCH,
    STATUS_SPAN_OUT_OF_RANGE,
    resolve_chat_span,
    resolve_chat_span_or_missing,
    shift_span,
)
from _readout import resolve_model_path  # noqa: E402
from _terms_util import find_term_span, surface_forms  # noqa: E402
from prompts import instruct_prompt_from_record  # noqa: E402

DEFAULT_MODEL = "models/Qwen2.5-0.5B-Instruct"
DEFAULT_DATASET = "data/processed/dataset.jsonl"
EXTRA_MODELS = ("models/Qwen2.5-1.5B-Instruct", "models/Qwen2.5-7B-Instruct",
                "models/Qwen2.5-14B-Instruct", "models/Llama-3.2-1B-Instruct")
PRIOR_SMOKE_DS = ROOT / "results/repair_20260917/dsh001/smoke/dataset_smoke.jsonl"
PRIOR_SMOKE_OUT = ROOT / "results/repair_20260917/dsh001/artifacts/dsh001_smoke_15bi.jsonl"


class _StrTokens:
    def __init__(self, tok):
        self._tok = tok

    def to_str_tokens(self, prompt):
        ids = self._tok(prompt, add_special_tokens=False)["input_ids"]
        return [self._tok.decode([i]) for i in ids]


def old_first_match_offset(inner_ids, chat_ids):
    """旧 `chat_prefix_len()` 的行为：取第一次匹配，找不到返回 0（仅用于对比）。"""
    for start in range(len(chat_ids) - len(inner_ids) + 1):
        if chat_ids[start:start + len(inner_ids)] == inner_ids:
            return start
    return 0


def occurrences(chat_ids, inner_ids):
    n, m = len(chat_ids), len(inner_ids)
    if m == 0 or m > n:
        return []
    return [i for i in range(n - m + 1) if chat_ids[i:i + m] == inner_ids]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tokenize_instruct(tok, rec):
    prompt = instruct_prompt_from_record(rec)
    enc = tok.apply_chat_template([{"role": "user", "content": prompt}],
                                  add_generation_prompt=True, tokenize=True)
    chat_ids = [int(x) for x in (enc.input_ids if hasattr(enc, "input_ids") else enc)]
    inner_ids = [int(x) for x in tok(prompt, add_special_tokens=False)["input_ids"]]
    return prompt, chat_ids, inner_ids


def check_records(tok, records, limit=0):
    """逐条检查，返回统计 + 每条 (term, condition) 的明细（供复算）。"""
    stats = {
        "n_records": 0,
        "occurrence_histogram": {},
        "span0_found": 0,
        "status_counts": {},
        "offset_min": None, "offset_max": None,
        "offset_equals_old_first_match": 0,
        "span_in_range": 0,
        "span_decode_contains_term": 0,
        "multi_token_spans": 0,
        "failures": [],
        "records": [],
    }
    picked = records[:limit] if limit else records
    for rec in picked:
        stats["n_records"] += 1
        prompt, chat_ids, inner_ids = tokenize_instruct(tok, rec)
        occ = occurrences(chat_ids, inner_ids)
        hist = stats["occurrence_histogram"]
        hist[str(len(occ))] = hist.get(str(len(occ)), 0) + 1

        span0 = find_term_span(_StrTokens(tok), prompt, rec["term"])
        if span0 is not None:
            stats["span0_found"] += 1
        cs = resolve_chat_span_or_missing(tok, prompt, chat_ids, span0,
                                          expect_forms=surface_forms(rec["term"]))
        stats["status_counts"][cs.status] = stats["status_counts"].get(cs.status, 0) + 1

        detail = {"term": rec["term"], "condition": rec["condition"],
                  "prompt_len": len(chat_ids), "inner_len": len(inner_ids),
                  "n_occurrences": len(occ), "span0": list(span0) if span0 else None,
                  "status": cs.status, "offset": cs.offset,
                  "span": list(cs.span) if cs.span else None,
                  "reason": cs.reason}
        if not cs.ok:
            stats["failures"].append(detail)
            stats["records"].append(detail)
            continue

        old = old_first_match_offset(inner_ids, chat_ids)
        if cs.offset == old:
            stats["offset_equals_old_first_match"] += 1
        else:
            stats["failures"].append({**detail, "old_first_match_offset": old})
        stats["offset_min"] = cs.offset if stats["offset_min"] is None else min(stats["offset_min"], cs.offset)
        stats["offset_max"] = cs.offset if stats["offset_max"] is None else max(stats["offset_max"], cs.offset)
        if 0 <= cs.span[0] <= cs.span[1] < len(chat_ids):
            stats["span_in_range"] += 1
        if cs.span[1] > cs.span[0]:
            stats["multi_token_spans"] += 1
        decoded = tok.decode(chat_ids[cs.span[0]:cs.span[1] + 1]).strip().lower()
        forms = surface_forms(rec["term"])
        if any(decoded.startswith(f) for f in forms):
            stats["span_decode_contains_term"] += 1
        else:
            stats["failures"].append({**detail, "decoded": decoded})
        detail.update({
            "span_token_ids": chat_ids[cs.span[0]:cs.span[1] + 1],
            "span_decoded": tok.decode(chat_ids[cs.span[0]:cs.span[1] + 1]),
            "inner_span_token_ids": inner_ids[span0[0]:span0[1] + 1],
            "inner_span_decoded": tok.decode(inner_ids[span0[0]:span0[1] + 1]),
            "old_first_match_offset": old,
        })
        stats["records"].append(detail)
    return stats


def negative_controls(tok, records):
    """在真实 token 序列上构造三种不可验证情形，确认 helper 全部 fail closed。"""
    rec = records[0]
    prompt, chat_ids, inner_ids = tokenize_instruct(tok, rec)
    span0 = find_term_span(_StrTokens(tok), prompt, rec["term"])
    out = {"record": f"{rec['term']}/{rec['condition']}", "offset": None}

    # 1) 无匹配：把 chat 序列里 inner 序列的首 token 改掉（模拟 tokenizer 漂移）
    broken = list(chat_ids)
    start = old_first_match_offset(inner_ids, chat_ids)
    broken[start] = (inner_ids[0] + 1) % (max(chat_ids) + 2)
    cs = resolve_chat_span_or_missing(tok, prompt, broken, span0,
                                      expect_forms=surface_forms(rec["term"]))
    out["no_match"] = {"status": cs.status, "span": cs.span, "reason": cs.reason,
                       "expected": STATUS_NO_MATCH}

    # 2) 重复匹配：真实 inner 序列拼两次
    duplicated = inner_ids + [0] + inner_ids
    cs = resolve_chat_span_or_missing(tok, prompt, duplicated, (0, span0[1]),
                                      expect_forms=None)
    out["multiple_matches"] = {"status": cs.status, "span": cs.span,
                               "match_count": cs.match_count, "matches": list(cs.matches),
                               "expected": STATUS_MULTIPLE_MATCHES}

    # 3) 越界：真实 span0 + 真实 offset，但 chat 长度被截短
    cs = resolve_chat_span_or_missing(tok, prompt, chat_ids, span0)
    out["offset"] = cs.offset
    try:
        shift_span(span0, cs.offset, span0[1] + cs.offset)
        out["span_out_of_range"] = {"status": None, "expected": STATUS_SPAN_OUT_OF_RANGE}
    except Exception as exc:                       # ChatSpanError
        out["span_out_of_range"] = {"status": getattr(exc, "status", type(exc).__name__),
                                    "reason": str(exc),
                                    "expected": STATUS_SPAN_OUT_OF_RANGE}

    # 4) 严格模式确实会抛错（无匹配那份）
    from _chat_span import ChatSpanError
    try:
        resolve_chat_span(tok, prompt, broken, span0)
        out["strict_raises"] = False
    except ChatSpanError as exc:
        out["strict_raises"] = True
        out["strict_status"] = exc.status
    out["all_fail_closed"] = (
        out["no_match"]["status"] == STATUS_NO_MATCH
        and out["multiple_matches"]["status"] == STATUS_MULTIPLE_MATCHES
        and out["span_out_of_range"]["status"] == STATUS_SPAN_OUT_OF_RANGE
        and out["strict_raises"] is True)
    return out


def prior_artifact_check(tok):
    if not (PRIOR_SMOKE_DS.exists() and PRIOR_SMOKE_OUT.exists()):
        return {"available": False}
    recs = {(r["term"], r["condition"]): r
            for r in (json.loads(l) for l in PRIOR_SMOKE_DS.read_text(encoding="utf-8").splitlines()
                      if l.strip())}
    rows = [json.loads(l) for l in PRIOR_SMOKE_OUT.read_text(encoding="utf-8").splitlines() if l.strip()]
    details, mismatches = [], []
    for row in rows:
        rec = recs[(row["term"], row["condition"])]
        prompt, chat_ids, inner_ids = tokenize_instruct(tok, rec)
        span0 = find_term_span(_StrTokens(tok), prompt, rec["term"])
        cs = resolve_chat_span(tok, prompt, chat_ids, span0,
                               expect_forms=surface_forms(rec["term"]))
        ok = (cs.ok and list(cs.span) == [row["term_start"], row["term_end"]]
              and len(chat_ids) == row["prompt_len"])
        detail = {"term": row["term"], "condition": row["condition"],
                  "prior_term_span": [row["term_start"], row["term_end"]],
                  "new_term_span": list(cs.span) if cs.span else None,
                  "prior_prompt_len": row["prompt_len"], "new_prompt_len": len(chat_ids),
                  "offset": cs.offset, "status": cs.status, "equal": ok}
        details.append(detail)
        if not ok:
            mismatches.append(detail)
    return {"available": True, "artifact": str(PRIOR_SMOKE_OUT.relative_to(ROOT)),
            "artifact_sha256": sha256(PRIOR_SMOKE_OUT), "n_rows": len(rows),
            "n_equal": len(rows) - len(mismatches), "mismatches": mismatches,
            "rows": details}


def build_report(records, limit, extra_models, json_path):
    model_dir = resolve_model_path(DEFAULT_MODEL)
    tok = AutoTokenizer.from_pretrained(model_dir, local_files_only=True)
    t0 = time.time()
    main = check_records(tok, records, limit=limit)
    print(f"== 0.5B-Instruct tokenizer 主检查（{main['n_records']} 条，{time.time()-t0:.1f}s）==")
    print(f"  inner 序列出现次数直方图：{main['occurrence_histogram']}")
    print(f"  span0 命中={main['span0_found']}/{main['n_records']}；status={main['status_counts']}")
    print(f"  偏移范围=[{main['offset_min']}, {main['offset_max']}]；"
          f"与旧 first-match 一致={main['offset_equals_old_first_match']}/{main['n_records']}")
    print(f"  span 在范围内={main['span_in_range']}/{main['n_records']}；"
          f"解码含术语={main['span_decode_contains_term']}/{main['n_records']}；"
          f"多 token span={main['multi_token_spans']}")

    picks = list(main["records"][:1])
    picks += [d for d in main["records"] if d["span"][1] > d["span"][0] and d not in picks][:1]
    picks += [d for d in main["records"] if d not in picks][:max(0, 2 - len(picks))]
    print("\n== 真实冻结输入的实际 term token span（≥2 条，可复核）==")
    for d in picks[:2]:
        print(f"  [{d['term']}/{d['condition']}] inner_len={d['inner_len']} "
              f"inner_span={d['span0']}→{d['inner_span_token_ids']} {d['inner_span_decoded']!r}")
        print(f"      chat_len={d['prompt_len']} offset={d['offset']} "
              f"span={d['span']}→{d['span_token_ids']} {d['span_decoded']!r} "
              f"（旧 first-match offset={d['old_first_match_offset']}）")

    neg = negative_controls(tok, records)
    print(f"\n== 负向控制（真实 token 序列）==\n  no_match={neg['no_match']['status']} "
          f"multiple_matches={neg['multiple_matches']['status']} "
          f"out_of_range={neg['span_out_of_range']['status']} "
          f"strict_raises={neg['strict_raises']} → all_fail_closed={neg['all_fail_closed']}")

    prior = prior_artifact_check(tok)
    if prior.get("available"):
        print(f"\n== 旧代码烟测产物对比（{prior['n_equal']}/{prior['n_rows']} 一致）==")
        for d in prior["rows"]:
            print(f"  {d['term']}/{d['condition']}: 旧 span={d['prior_term_span']} "
                  f"新 span={d['new_term_span']} offset={d['offset']} equal={d['equal']}")
    else:
        print("\n== 旧代码烟测产物：不存在，跳过 ==")

    extra = {}
    if extra_models:
        print("\n== 额外 instruct tokenizer 抽查（同项检查）==")
        for m in extra_models:
            try:
                t = AutoTokenizer.from_pretrained(resolve_model_path(m), local_files_only=True)
                st = check_records(t, records, limit=limit)
                extra[m] = {"n_records": st["n_records"],
                            "occurrence_histogram": st["occurrence_histogram"],
                            "status_counts": st["status_counts"],
                            "offset_min": st["offset_min"], "offset_max": st["offset_max"],
                            "offset_equals_old_first_match": st["offset_equals_old_first_match"],
                            "span_decode_contains_term": st["span_decode_contains_term"],
                            "failures": st["failures"][:3]}
                print(f"  {m}: occ={st['occurrence_histogram']} status={st['status_counts']} "
                      f"offset=[{st['offset_min']},{st['offset_max']}] "
                      f"旧偏移一致={st['offset_equals_old_first_match']}/{st['n_records']} "
                      f"失败={len(st['failures'])}")
            except Exception as exc:                      # tokenizer 不兼容时如实记录
                extra[m] = {"error": f"{type(exc).__name__}: {exc}"}
                print(f"  {m}: 跳过（{type(exc).__name__}: {str(exc)[:80]}）")

    required_ok = (
        set(main["occurrence_histogram"]) == {"1"}
        and main["span0_found"] == main["n_records"]
        and set(main["status_counts"]) == {"ok"}
        and main["offset_equals_old_first_match"] == main["n_records"]
        and main["span_in_range"] == main["n_records"]
        and main["span_decode_contains_term"] == main["n_records"]
        and not main["failures"]
        and neg["all_fail_closed"]
        and (not prior.get("available") or not prior["mismatches"])
        and all("failures" not in v or not v.get("failures") for v in extra.values())
        and not any("error" in v for v in extra.values()))
    report = {
        "script": str(Path(__file__).relative_to(ROOT)),
        "model_tokenizer": DEFAULT_MODEL,
        "model_tokenizer_resolved": model_dir,
        "dataset": DEFAULT_DATASET,
        "dataset_sha256": sha256(ROOT / DEFAULT_DATASET),
        "limit": limit,
        "main": main,
        "evidence_records": picks[:2],
        "negative_controls": neg,
        "prior_artifact": prior,
        "extra_tokenizers": extra,
        "required_checks_passed": required_ok,
    }
    if json_path:
        out = Path(json_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\n写出 {out}")
    print(f"\nREQUIRED_CHECKS_PASSED={required_ok}")
    return 0 if required_ok else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default="")
    ap.add_argument("--limit", type=int, default=0, help="只查前 N 条（0=全部）")
    ap.add_argument("--no-extra", action="store_true", help="跳过额外 tokenizer")
    args = ap.parse_args()
    records = [json.loads(l) for l in (ROOT / DEFAULT_DATASET).read_text(encoding="utf-8").splitlines()
               if l.strip()]
    print(f"数据集 {DEFAULT_DATASET}：{len(records)} 条（sha256={sha256(ROOT / DEFAULT_DATASET)[:16]}…）")
    return build_report(records, args.limit, () if args.no_extra else EXTRA_MODELS, args.json)


if __name__ == "__main__":
    raise SystemExit(main())
