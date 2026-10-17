#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""item 方差实验 —— 回应审查《总体评估与短板修订》第 2 项（"每词只有一句"）。

## 问题

原刺激集里每个 `(术语, 条件)` **只有一句**，于是**术语方差与句子方差完全共线**：
无法区分"这一操纵有效"与"这 224 句话恰好有效"。

## 做法（审查方给的折中方案，本脚本把它做成可复现的）

对第二句语料（`scripts/terms_sent2.py`，81 词 × 2 句）在**同一批术语**上重跑 cond1/cond2，
得到每个术语的**第二个语境效应** `d2 = cond2' − cond1'`，与第一句的 `d1` 配对：

- **效应量** = `mean(d1)` 与 `mean(d2)`（应当都显著为正）
- **item 方差** = `sd(d1 − d2) / sqrt(2)`（同一术语换一句带来的波动）
- **比值** = item 方差 / 效应量

判据（审查方给的）：
- **item 方差 ≪ 效应** → 短板降为"可忽略"，正文一句话带过
- **两者量级接近** → 短板升回必修，需要认真补语料

## 用法

    .venv/bin/python scripts/20_item_variance.py --model models/Qwen2.5-1.5B --tag itemvar-15b
    .venv/bin/python scripts/20_item_variance.py --model models/Qwen2.5-7B --tag itemvar-7b --dtype bfloat16 --big
"""

from __future__ import annotations

import argparse
import json
import statistics as st
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from _readout import atomic_write_jsonl, load_done_keys, preflight_candidates, resolve_model_path  # noqa: E402
from _terms_util import find_term_span  # noqa: E402
from prompts import ANSWER_CUE, build_prompt  # noqa: E402
from terms import TERMS  # noqa: E402
from terms_sent2 import SENT2  # noqa: E402

EXCLUDE = {"burst", "push", "flash", "skip", "tempo", "drop", "lock", "life"}
OUT = ROOT / "results" / "analysis"


def build_units() -> list[dict]:
    """生成 (term, 句子来源, 条件) 单元。句子来源 = sent1 / sent2。"""
    by = {t["term"]: t for t in TERMS}
    units = []
    for term, d in sorted(SENT2.items()):
        rec = by.get(term)
        if rec is None or term in EXCLUDE:
            continue
        for src, sent in (("sent1", rec["sent_everyday"]), ("sent2", d["sent_everyday"])):
            units.append(dict(term=term, shift_type=rec["shift_type"], src=src,
                              condition="cond1_default", sentence=sent,
                              cand_everyday=rec["everyday_zh"], cand_gaming=rec["gaming_zh"]))
        for src, sent in (("sent1", rec["sent_gaming"]), ("sent2", d["sent_gaming"])):
            units.append(dict(term=term, shift_type=rec["shift_type"], src=src,
                              condition="cond2_gaming", sentence=sent,
                              cand_everyday=rec["everyday_zh"], cand_gaming=rec["gaming_zh"]))
    for u in units:
        u["prompt"] = build_prompt(u["sentence"], glossary=None, fewshot=True, term=u["term"])
        u["key"] = f"{u['term']}|{u['src']}|{u['condition']}"
    return units


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="")
    ap.add_argument("--analyze-only", action="store_true", help="仅读已有结果，不加载模型")
    ap.add_argument("--tag", required=True)
    ap.add_argument("--device", default="mps")
    ap.add_argument("--dtype", default="float32")
    ap.add_argument("--big", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    if args.analyze_only:
        out_path = OUT / f"itemvar_{args.tag}.jsonl"
        rows = [json.loads(l) for l in out_path.read_text().splitlines() if l.strip()]
        return summarize(rows, args.tag, out_path)
    if not args.model:
        ap.error("生成模式需要 --model；只重算请用 --analyze-only")
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from _run_guard import prepare_run, finish_run
    mp = resolve_model_path(args.model)
    units = build_units()
    if args.limit:
        units = units[:args.limit]
    out_path = OUT / f"itemvar_{args.tag}.jsonl"
    manifest = prepare_run(out_path, units, mp,
        {"dtype": args.dtype, "device": args.device, "version": "item-v2"}, __file__,
        key_fields=("term", "src", "condition"))
    tok = AutoTokenizer.from_pretrained(mp, local_files_only=True)
    dtype = {"float32": torch.float32, "bfloat16": torch.bfloat16,
             "float16": torch.float16}[args.dtype]
    model = AutoModelForCausalLM.from_pretrained(
        mp, dtype=dtype, low_cpu_mem_usage=True, local_files_only=True).to(args.device).eval()

    units = build_units()
    if args.limit:
        units = units[: args.limit]
    out_path = OUT / f"itemvar_{args.tag}.jsonl"
    rows, done = ([], set()) if args.force else load_done_keys(out_path)
    print(f"[{args.tag}] item 方差实验 | {args.model} | 单元={len(units)} | 已有={len(rows)}", flush=True)

    _pf = preflight_candidates(tok, units)
    print(f"[{args.tag}] 跑前体检：两候选首 token 相同 {_pf['same_first_token']}/{_pf['n_pairs']}"
          f" | 字节回退 {_pf['byte_fallback_rate']:.1%} → {_pf['verdict']}", flush=True)

    class W:
        def __init__(self, t):
            self._t = t

        def to_str_tokens(self, p):
            return [self._t.decode([i]) for i in self._t(p, add_special_tokens=False)["input_ids"]]

    w = W(tok)
    n = 0
    for u in units:
        if (u["term"], u["src"], u["condition"]) in {(r["term"], r["src"], r["condition"]) for r in rows}:
            continue
        ids = tok(u["prompt"], add_special_tokens=False)["input_ids"]
        span = find_term_span(w, u["prompt"], u["term"])
        t = torch.tensor([ids], device=args.device)
        with torch.no_grad():
            logits = model(t).logits[0].float().to("cpu")
        last = logits[len(ids) - 1]
        e = tok(u["cand_everyday"], add_special_tokens=False)["input_ids"]
        g = tok(u["cand_gaming"], add_special_tokens=False)["input_ids"]
        e = [i for i in e if tok.decode([i]).strip()]
        g = [i for i in g if tok.decode([i]).strip()]
        margin = (last[g[0]] - last[e[0]]).item() if e and g and e[0] != g[0] else None
        rows.append(dict(term=u["term"], shift_type=u["shift_type"], src=u["src"],
                         condition=u["condition"], sentence=u["sentence"],
                         margin_readout=margin, term_end=(span[1] if span else None),
                         prompt_len=len(ids)))
        n += 1
        if n % 50 == 0:
            atomic_write_jsonl(out_path, rows)
            print(f"    {n} 单元", flush=True)
        if args.big and n % 10 == 0:
            import gc
            gc.collect()
            if args.device == "mps":
                torch.mps.empty_cache()
    atomic_write_jsonl(out_path, rows)

    finish_run(manifest, rows)
    return summarize(rows, args.tag, out_path)


def summarize(rows, tag, out_path):
    # ---------------- 汇总 ----------------
    per: dict[str, dict[str, float]] = {}
    for r in rows:
        if r["margin_readout"] is None:
            continue
        per.setdefault(r["term"], {})[f"{r['src']}|{r['condition']}"] = r["margin_readout"]
    d1 = {t: v["sent1|cond2_gaming"] - v["sent1|cond1_default"] for t, v in per.items()
          if "sent1|cond2_gaming" in v and "sent1|cond1_default" in v}
    d2 = {t: v["sent2|cond2_gaming"] - v["sent2|cond1_default"] for t, v in per.items()
          if "sent2|cond2_gaming" in v and "sent2|cond1_default" in v}
    common = sorted(set(d1) & set(d2))
    print(f"\n{'='*74}\nitem 方差实验（{tag}）n={len(common)} 个术语\n{'='*74}")
    if len(common) < 5:
        print("  样本不足")
        return 0
    a = [d1[t] for t in common]
    b = [d2[t] for t in common]
    diff = [y - x for x, y in zip(a, b)]
    eff = st.mean(a + b)  # 已对两组全部观测取平均，不再除以 2
    item_sd = st.pstdev(diff) / (2 ** 0.5) if len(diff) > 1 else float("nan")
    print(f"  第一句语境效应 mean(d1) = {st.mean(a):+.2f}  (sd {st.pstdev(a):.2f})")
    print(f"  第二句语境效应 mean(d2) = {st.mean(b):+.2f}  (sd {st.pstdev(b):.2f})")
    print(f"  两句之差 mean(d2-d1)     = {st.mean(diff):+.2f}  (sd {st.pstdev(diff):.2f})")
    print(f"\n  **效应量**  = {eff:+.2f} nats")
    print(f"  **item 方差**（换一句带来的 sd）= {item_sd:.2f} nats")
    print(f"  **比值 item/效应** = {item_sd/abs(eff) if eff else float("nan"):.2f}")
    print("\n此比值是描述性统计，没有通用合格阈值；不能据此宣布结论与句子无关。")
    # 同向率
    same = sum(1 for t in common if (d1[t] > 0) == (d2[t] > 0))
    print(f"\n  两句效应**同向**的术语：{same}/{len(common)} = {same/len(common):.1%}")
    for stype in sorted({per[t].get("stype", "") for t in common} | {r["shift_type"] for r in rows}):
        sub = [t for t in common if next(r["shift_type"] for r in rows if r["term"] == t) == stype]
        if len(sub) < 5:
            continue
        print(f"    {stype:<14} n={len(sub):<3} d1={st.mean([d1[t] for t in sub]):+.2f}"
              f"  d2={st.mean([d2[t] for t in sub]):+.2f}")
    print(f"\n产物：{out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
