#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""表征—行为关联分析：用"两个语境下的激活差异"预测"义项边际差异"。

## 为什么需要这个（以及为什么放弃 patching）

`04_patch.py` 的同位干预在 46 个术语上**没有可检出的效应**：
- 真移植 +0.94，置零对照 +2.30，随机 +1.62，跨术语 +2.45
- 真移植 − 置零 = **−1.36**（为正的只有 16/46）

也就是说：**只要动了激活，边际就往游戏义移动约 +2 nats，搬什么内容无关紧要**。
这个效应来自扰动本身（改变向量会改变它投影到"义项方向"上的分量），
不是"搬过去的义项信息"。所以 patching 这条路在本设置下**不可用**，
硬讲"知道但没调用"会站不住。

替代方案（本脚本）：不干预，直接问一个可检验的关联问题——

    Q: 两个语境在术语位置造成的**表征差异**，能不能预测
       两个语境造成的**行为差异**？

如果表征差异大 → 行为差异也大，说明术语位置的表示确实携带了
影响义项选择的语境信息（这是"表征—行为"链条的证据，不是因果，但强于纯曲线观察）。

## 指标

对每个术语：
    repr_dist_cos  = 1 - cos( 游戏框架下的术语激活 , 日常框架下的术语激活 )
    repr_dist_l2   = ||a_gaming - a_everyday|| / ||a_everyday||      （相对欧氏距离）
    behav_gap      = margin(cond5_frame_gaming) - margin(cond4_frame_everyday)

然后算 repr_dist 与 behav_gap 的 Pearson / Spearman 相关，看是否同向。

## 输出

- 每个术语一行的表（写到 results/analysis/repr_behav_<tag>.csv）
- 相关系数 + 分层检查（表征差异大/中/小的三组，行为差异各是多少）
- 层曲线：逐层的相关系数，看"哪一层的表征最能解释行为差异"

用法：
    .venv/bin/python scripts/07_repr_behavior.py --model Qwen/Qwen2.5-1.5B --tag qwen2.5-1.5b-v4
    .venv/bin/python scripts/07_repr_behavior.py --model models/Qwen2.5-7B/snapshots/xxx --tag qwen2.5-7b --hf
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import statistics as st
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
os.environ["PYTORCH_MPS_HIGH_WATERMARK_RATIO"] = os.environ.get("MPS_WM_HIGH", "0.6")
os.environ["PYTORCH_MPS_LOW_WATERMARK_RATIO"] = os.environ.get("MPS_WM_LOW", "0.4")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

import torch  # noqa: E402

COND_A = "cond4_frame_everyday"   # 日常框架
COND_B = "cond5_frame_gaming"     # 游戏框架
EXCLUDE = {"burst", "flash"}      # 两义项中文首字相同，边际读数不可用


def pearson(xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    if n < 3:
        return float("nan")
    mx, my = st.mean(xs), st.mean(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    return num / (dx * dy) if dx and dy else float("nan")


def spearman(xs: list[float], ys: list[float]) -> float:
    def rank(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        for pos, i in enumerate(order):
            r[i] = float(pos)
        return r
    return pearson(rank(xs), rank(ys))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen2.5-1.5B")
    ap.add_argument("--tag", default="qwen2.5-1.5b-v4")
    ap.add_argument("--baseline", default="", help="行为结果 jsonl，默认 results/baseline/<tag>.jsonl")
    ap.add_argument("--device", default="mps")
    ap.add_argument("--dtype", default="", help="float32 / bfloat16，默认按模型大小自动")
    ap.add_argument("--hf", action="store_true", help="用原生 transformers（7B 必须）")
    ap.add_argument("--layers", default="", help="只算这些层（默认全部）")
    args = ap.parse_args()

    base_path = Path(args.baseline) if args.baseline else (ROOT / "results" / "baseline" / f"{args.tag}.jsonl")
    rows = [json.loads(l) for l in base_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    by_key = {(r["term"], r["condition"]): r for r in rows}
    terms = sorted({r["term"] for r in rows if r["term"] not in EXCLUDE})
    print(f"[{args.tag}] 术语数={len(terms)}  行为数据={base_path.name}")

    # HF 路径通常是 7B+，默认 bf16 省内存；显式 --dtype 优先
    if args.dtype:
        dtype = {"float32": torch.float32, "bfloat16": torch.bfloat16, "float16": torch.float16}[args.dtype]
    else:
        dtype = torch.bfloat16 if args.hf else torch.float32

    if args.hf:
        from transformers import AutoModelForCausalLM, AutoTokenizer
        # 允许传软链目录：HF 在 local_files_only 下不认软链，需要 resolve 成真实路径
        model_path = str(Path(args.model).resolve()) if Path(args.model).exists() else args.model
        tok = AutoTokenizer.from_pretrained(model_path, local_files_only=True)
        model = AutoModelForCausalLM.from_pretrained(
            model_path, dtype=dtype, low_cpu_mem_usage=True, local_files_only=True
        ).to(args.device)
        model.eval()
        n_layers = model.config.num_hidden_layers + 1   # hidden_states 含 embedding 输出

        def get_hidden(prompt: str) -> list[torch.Tensor]:
            ids = tok(prompt, return_tensors="pt", add_special_tokens=False)["input_ids"].to(args.device)
            with torch.no_grad():
                out = model(ids, output_hidden_states=True)
            return [h[0].detach().to("cpu", torch.float32) for h in out.hidden_states]

        def term_pos(prompt: str, term: str) -> int | None:
            enc = tok(prompt, add_special_tokens=False, return_offsets_mapping=True)
            low = prompt.lower()
            idx = max([low.rfind(f) for f in (term, term + "ed", term + "s", term + "ing")])
            if idx < 0:
                return None
            for pos, (s, e) in enumerate(enc["offset_mapping"]):
                if s <= idx < e:
                    return pos
            return None
    else:
        from transformer_lens import HookedTransformer
        model = HookedTransformer.from_pretrained(
            args.model, device=args.device, dtype=dtype, fold_ln=True,
            center_unembed=False, center_writing_weights=False, default_prepend_bos=False,
        )
        model.eval()
        tok = model.tokenizer
        n_layers = model.cfg.n_layers

        def get_hidden(prompt: str) -> list[torch.Tensor]:
            want = {f"blocks.{l}.hook_resid_post" for l in range(n_layers)}
            model.reset_hooks()
            with torch.no_grad():
                _, cache = model.run_with_cache(prompt, names_filter=lambda n: n in want)
            model.reset_hooks()
            return [cache[f"blocks.{l}.hook_resid_post"][0].detach().to("cpu", torch.float32)
                    for l in range(n_layers)]

        from _terms_util import find_term_index

        def term_pos(prompt: str, term: str) -> int | None:
            return find_term_index(model, prompt, term)

    want_layers = ([int(x) for x in args.layers.split(",") if x.strip()]
                   if args.layers else list(range(n_layers)))

    records = []
    t0 = __import__("time").time()
    for i, term in enumerate(terms, 1):
        ra, rb = by_key.get((term, COND_A)), by_key.get((term, COND_B))
        if not ra or not rb:
            continue
        if ra.get("margin_term") is None or rb.get("margin_term") is None:
            continue
        behav_gap = rb["margin_term"] - ra["margin_term"]

        # 行为数据里没有 prompt，需要从数据集重建
        ds = [json.loads(l) for l in
              (ROOT / "data" / "processed" / "dataset.jsonl").read_text(encoding="utf-8").splitlines()
              if l.strip()]
        by_key_ds = {(d["term"], d["condition"]): d for d in ds}
        pa = by_key_ds[(term, COND_A)]["prompt"]
        pb = by_key_ds[(term, COND_B)]["prompt"]
        posa, posb = term_pos(pa, term), term_pos(pb, term)
        if posa is None or posb is None:
            continue

        ha, hb = get_hidden(pa), get_hidden(pb)
        row = {"term": term, "shift_type": ra["shift_type"], "behav_gap": round(behav_gap, 4)}
        for l in want_layers:
            if l >= len(ha) or l >= len(hb):
                continue
            va, vb = ha[l][posa], hb[l][posb]
            cos = torch.nn.functional.cosine_similarity(va, vb, dim=0).item()
            l2 = (va - vb).norm().item() / max(1e-6, va.norm().item())
            row[f"cos_L{l}"] = round(cos, 4)
            row[f"l2_L{l}"] = round(l2, 4)
        records.append(row)
        if i % 10 == 0:
            print(f"  {i}/{len(terms)}  {__import__('time').time() - t0:.0f}s", flush=True)

    out_dir = ROOT / "results" / "analysis"
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / f"repr_behav_{args.tag}.csv"
    if records:
        keys = ["term", "shift_type", "behav_gap"] + [k for k in records[0] if k.startswith(("cos_L", "l2_L"))]
        with csv_path.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keys)
            w.writeheader()
            for r in records:
                w.writerow(r)
        print(f"写出 {csv_path.relative_to(ROOT)}")

    # ---- 关联分析 ----
    print(f"\n== 表征差异 vs 行为差异（n={len(records)}）==")
    print(f"{'层':>4}{'cos均值':>10}{'L2均值':>10}{'r(1-cos,gap)':>14}{'ρ(L2,gap)':>12}")
    gaps = [r["behav_gap"] for r in records]
    best = None
    for l in want_layers:
        cs = [r.get(f"cos_L{l}") for r in records]
        ls = [r.get(f"l2_L{l}") for r in records]
        if any(c is None for c in cs) or any(x is None for x in ls):
            continue
        dist_cos = [1 - c for c in cs]
        r1 = pearson(dist_cos, gaps)
        r2 = spearman(ls, gaps)
        if l % 4 == 0 or l == want_layers[-1]:
            print(f"{l:>4}{st.mean(cs):>10.3f}{st.mean(ls):>10.3f}{r1:>14.3f}{r2:>12.3f}")
        if best is None or (not math.isnan(r1) and abs(r1) > abs(best[1])):
            best = (l, r1, r2, st.mean(ls))

    if best:
        l, r1, r2, ml2 = best
        print(f"\n最强关联在第 {l} 层：r(1−cos, 行为差异) = {r1:+.3f}，"
              f"ρ(L2, 行为差异) = {r2:+.3f}，平均相对距离 = {ml2:.3f}")
        # 分层检查
        srt = sorted(records, key=lambda r: r.get(f"l2_L{l}", 0))
        k = max(1, len(srt) // 3)
        lo, mid, hi = srt[:k], srt[k:2 * k], srt[2 * k:]
        for name, grp in (("表征差异小", lo), ("中", mid), ("大", hi)):
            print(f"  {name:<10} n={len(grp):<3} 行为差异均值 = {st.mean([g['behav_gap'] for g in grp]):+.2f}")
        print("\n解读：如果表征差异大的组同时行为差异也大，说明术语位置的表示里")
        print("      确实含有影响义项选择的语境信息；否则说明义项分歧不在这里。")

    (out_dir / f"repr_behav_{args.tag}_summary.json").write_text(json.dumps({
        "tag": args.tag, "n": len(records), "best_layer": best[0] if best else None,
        "pearson_1mcos": round(best[1], 4) if best else None,
        "spearman_l2": round(best[2], 4) if best else None,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
