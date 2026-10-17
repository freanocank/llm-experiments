#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""自由生成与保守字面匹配。保留完整输出；不把共享汉字当作语义正确。
旧四分类只留在历史产物，修复后新 tag 使用 literal-v2。所有非精确答案待复核。
--instruct 使用数据集原 prompt 加 chat 包装，不等同于 02 的 instruct_chat_v1。
"""

from __future__ import annotations

import argparse
import json
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from _readout import atomic_write_jsonl, load_done_keys, preflight_candidates, resolve_model_path  # noqa: E402

DATASET = ROOT / "data" / "processed" / "dataset.jsonl"
OUT = ROOT / "results" / "analysis"
EXCLUDE = {"burst", "push", "flash", "skip", "tempo", "drop", "lock", "life"}
CONDS = ["cond0_noctx", "cond1_default", "cond2_gaming", "cond3_glossary",
         "cond4_frame_everyday", "cond5_frame_gaming", "cond6_glossary_explain", "cond7_glossary_clean"]
LBL = {"cond0_noctx": "无语境", "cond1_default": "日常句", "cond2_gaming": "游戏句",
       "cond3_glossary": "术语表(译法)", "cond4_frame_everyday": "日常框架",
       "cond5_frame_gaming": "游戏框架", "cond6_glossary_explain": "术语表(含候选说明)", "cond7_glossary_clean": "术语表(无完整候选说明)"}


from _evaluation import classify_literal, LABELS
from _run_guard import prepare_run, finish_run


def judge(gen: str, ce: str, cg: str) -> str:
    """Literal matching only. Semantic correctness requires a separate review."""
    return classify_literal(gen, ce, cg)["literal_label"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--dataset", default=str(DATASET))
    ap.add_argument("--device", default="mps")
    ap.add_argument("--dtype", default="float32")
    ap.add_argument("--max-new", type=int, default=16, help="生成 token 数（默认 16，不是 6）")
    ap.add_argument("--big", action="store_true")
    ap.add_argument("--instruct", action="store_true",
                    help="用 chat 模板包裹 prompt（instruct 模型必须加，否则等于用错格式）")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    records = [json.loads(l) for l in Path(args.dataset).read_text(encoding="utf-8").splitlines() if l.strip()]
    records = [r for r in records if r["term"] not in EXCLUDE]
    if args.limit:
        records = records[:args.limit]
    if not records:
        raise ValueError("没有可生成的记录。")
    mp = resolve_model_path(args.model)
    out_path = OUT / f"freegen_{args.tag}.jsonl"
    manifest = prepare_run(out_path, records, mp,
        {"dtype": args.dtype, "device": args.device, "max_new": args.max_new,
         "instruct": args.instruct, "prompt_style": "dataset_wrapped_chat" if args.instruct else "dataset_base",
         "evaluation": "literal-v2", "do_sample": False}, __file__)
    rows, done = ([], set()) if args.force else load_done_keys(out_path)
    tok = AutoTokenizer.from_pretrained(mp, local_files_only=True)
    dtype = {"float32": torch.float32, "bfloat16": torch.bfloat16, "float16": torch.float16}[args.dtype]
    model = AutoModelForCausalLM.from_pretrained(
        mp, dtype=dtype, low_cpu_mem_usage=True, local_files_only=True).to(args.device).eval()
    print(f"[{args.tag}] 自由生成 | {args.model} | 单元={len(records)} | max_new={args.max_new}", flush=True)
    _pf = preflight_candidates(tok, records)
    print(f"[{args.tag}] 跑前体检：{_pf['verdict']}（两候选首 token 相同 {_pf['same_first_token']}/{_pf['n_pairs']}）", flush=True)

    n = 0
    for rec in records:
        if (rec["term"], rec["condition"]) in done:
            continue
        if args.instruct:
            enc = tok.apply_chat_template([{"role": "user", "content": rec["prompt"]}],
                                          add_generation_prompt=True, tokenize=True)
            ids = enc.input_ids if hasattr(enc, "input_ids") else enc
        else:
            ids = tok(rec["prompt"], add_special_tokens=False)["input_ids"]
        t = torch.tensor([ids], device=args.device)
        with torch.no_grad():
            gen = model.generate(t, max_new_tokens=args.max_new, do_sample=False,
                                 pad_token_id=tok.eos_token_id or 0)
        txt = tok.decode(gen[0][len(ids):], skip_special_tokens=True)
        j = judge(txt, rec["cand_everyday"], rec["cand_gaming"])
        rows.append(dict(term=rec["term"], condition=rec["condition"],
                         shift_type=rec.get("shift_type"),
                         cand_everyday=rec["cand_everyday"], cand_gaming=rec["cand_gaming"],
                         gen=txt, gen_first_line=(txt or "").strip().split("\n")[0].strip(),
                         judge=j, **classify_literal(txt, rec["cand_everyday"], rec["cand_gaming"])))
        n += 1
        done.add((rec["term"], rec["condition"]))
        if n % 10 == 0:
            atomic_write_jsonl(out_path, rows)
            print(f"    {n} 单元", flush=True)
        # P40 同类：**每个单元后显式释放**。原先只在 n%10 时清理，
        # 14B-Instruct 上实测第一条都没跑出来就把内存吃光（空闲降到 82MB、进程挂死）。
        # 14B 的 chat prompt 比 base 长，生成时 KV cache 也更大，所以必须逐条清。
        del gen, t
        import gc as _gc
        _gc.collect()
        if args.device == "mps":
            torch.mps.empty_cache()
    atomic_write_jsonl(out_path, rows)

    finish_run(manifest, rows)
    print("\n字面匹配汇总（不是翻译准确率；非精确答案需要语义复核）")
    for c in CONDS:
        group = [r for r in rows if r["condition"] == c]
        if not group:
            continue
        counts = {label: sum(r["judge"] == label for r in group) for label in LABELS}
        print(f"{LBL[c]} n={len(group)} {counts}")
    print(f"产物：{out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
