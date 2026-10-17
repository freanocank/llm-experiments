#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Tokenizer 体检 —— 跨家族复现的前置门槛（交接文档实验 4 的判据 1/2）。

首 token 口径要求"候选译文的第一个 token 是有意义的字"。
但不同分词器表现差很多：**Llama 系实测 18% 的中文候选首 token 是 UTF-8 字节碎片**，
在这种模型上首 token 口径不可用，必须改用整串打分。

本脚本对每个模型报三件事：
    1. 平均 token 数（每个候选译法被切成几个 token）
    2. **首 token 碎片率**（首 token 解码含 U+FFFD 的比例）
    3. 全 token 碎片率（所有 token 里含替换符的比例）

判据：首 token 碎片率 > 5% → 该模型必须改用整串口径（`margin_seq_norm` 那条路）。

用法：
    .venv/bin/python scripts/13_tokenizer_health.py
    .venv/bin/python scripts/13_tokenizer_health.py --models models/Qwen2.5-1.5B models/Llama-3.2-1B
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _readout import resolve_model_path

REPO_MODELS = [
    ("Qwen/Qwen2.5-0.5B", "Qwen2.5-0.5B"),
    ("Qwen/Qwen2.5-1.5B", "Qwen2.5-1.5B"),
    ("Qwen/Qwen2.5-14B", "Qwen2.5-14B"),
    ("models/Qwen2.5-0.5B-Instruct", "Qwen2.5-0.5B-Instruct"),
    ("models/Qwen2.5-1.5B-Instruct", "Qwen2.5-1.5B-Instruct"),
    ("models/Qwen2.5-7B-Instruct", "Qwen2.5-7B-Instruct"),
]
# 跨家族（从集中模型清单解析路径）
FAMILY_DIRS = ["Llama-3.2-1B", "Llama-3.2-1B-Instruct", "internlm2_5-1_8b",
               "internlm2_5-1_8b-chat", "Yi-1.5-9B", "Yi-1.5-9B-Chat",
               "DeepSeek-V2-Lite", "DeepSeek-V2-Lite-Chat"]


def check(tok, name: str, candidates: list[str]) -> dict:
    """体检两种**完全不同**的失败模式（P34）。

    早期版本只看第一种，于是给 InternLM2.5 判了"✅ 首 token 口径可用"——
    而它把 `一人团灭` 切成 `['一','人','团','灭']`，首 token 读数**完全无意义**。

    ① **字节回退**（UTF-8 碎片）：`tok.decode([i])` 里出现 U+FFFD。
       这是"这个 token 本身是半个字节"，与词表结构有关（早期的 `命数` 就是这类）。
    ② **切词粒度**：候选串被切成 **>1 个 token**。
       这不是错误，只是意味着"读第一个 token"读到的不是这个词。
       跨家族对比时这才是**主要风险**——不同家族的词表粒度差得非常远
       （Qwen2.5 / Llama-3.2 的英文是 BPE 合词，InternLM2.5 是**逐字符**）。

    判据：任一比率偏高（>5%）→ 该模型**必须**用整串口径（`margin_seq_norm` / 整词 logP）。
    """
    n_tok, all_bad, all_tot, multi = 0, 0, 0, 0
    for c in candidates:
        ids = tok(c, add_special_tokens=False)["input_ids"]
        n_tok += len(ids)
        all_tot += len(ids)
        all_bad += sum(1 for i in ids if "\ufffd" in tok.decode([i]))
        if len(ids) > 1:
            multi += 1
    n = max(1, len(candidates))
    frag_rate = all_bad / max(1, all_tot)
    multi_rate = multi / n
    bad = frag_rate > 0.05 or multi_rate > 0.05
    return {
        "model": name,
        "n_candidates": len(candidates),
        "avg_tokens": round(n_tok / n, 2),
        "byte_fallback_rate": round(frag_rate, 4),
        "multi_token_rate": round(multi_rate, 4),
        # 旧字段名保留，避免下游脚本读不到（语义 = 字节回退率）
        "first_token_frag_rate": round(frag_rate, 4),
        "all_token_frag_rate": round(frag_rate, 4),
        "verdict": ("❌ 首 token 口径不可用，须改整串" if bad
                    else "✅ 首 token 口径可用"),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*", default=[])
    ap.add_argument("--dataset", default=str(ROOT / "data" / "processed" / "dataset.jsonl"))
    args = ap.parse_args()

    ds = [json.loads(l) for l in Path(args.dataset).read_text(encoding="utf-8").splitlines() if l.strip()]
    cands: list[str] = []
    seen = set()
    for d in ds[:400]:
        for c in (d["cand_everyday"], d["cand_gaming"]):
            if c not in seen:
                seen.add(c)
                cands.append(c)
    print(f"用于体检的候选译法: {len(cands)} 个\n", flush=True)

    targets = [(m, m) for m in args.models] if args.models else []
    if not targets:
        for repo, name in REPO_MODELS:
            targets.append((repo, name))
        for d in FAMILY_DIRS:
            p = Path(resolve_model_path(d))
            if p.exists():
                targets.append((str(p), d))

    from transformers import AutoTokenizer
    rows = []
    for path, name in targets:
        path = resolve_model_path(path)
        p = Path(path)
        if not p.exists():
            try:
                tok = AutoTokenizer.from_pretrained(path, local_files_only=True)
            except Exception as e:  # noqa: BLE001
                print(f"  跳过 {name}: {type(e).__name__}", flush=True)
                continue
        else:
            try:
                tok = AutoTokenizer.from_pretrained(str(p.resolve()), local_files_only=True)
            except Exception as e:  # noqa: BLE001
                print(f"  跳过 {name}: {type(e).__name__}", flush=True)
                continue
        try:
            r = check(tok, name, cands)
        except Exception as e:  # noqa: BLE001
            print(f"  体检失败 {name}: {type(e).__name__}: {e}", flush=True)
            continue
        rows.append(r)
        print(f"  {name:<28} 平均 {r['avg_tokens']:>5} token  "
              f"字节回退 {r['byte_fallback_rate']:>6.2%}  "
              f"多token候选 {r['multi_token_rate']:>6.2%}  {r['verdict']}", flush=True)

    out = ROOT / "results" / "analysis" / "tokenizer_health.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n写出 {out.relative_to(ROOT)}")
    print("\n判据：字节回退率 或 多 token 候选率 > 5% → 该模型必须改用整串口径（margin_seq_norm / 整词 logP）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
