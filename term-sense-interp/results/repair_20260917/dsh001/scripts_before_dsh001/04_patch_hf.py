#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Activation patching v2: answer-position donors, displacement-matched controls.
This is an intervention measurement, not automatic proof of a semantic mechanism.
Historical outputs cannot be resumed into this design; use a new tag.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import statistics as st
import sys
import time
import warnings
from collections import defaultdict
from pathlib import Path

warnings.filterwarnings("ignore")
# MPS 内存水位：高 0.6 / 低 0.4（低必须小于高）。不要设 0.0 —— 会关掉护栏拖垮整机。
os.environ["PYTORCH_MPS_HIGH_WATERMARK_RATIO"] = os.environ.get("MPS_WM_HIGH", "0.6")
os.environ["PYTORCH_MPS_LOW_WATERMARK_RATIO"] = os.environ.get("MPS_WM_LOW", "0.4")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

import torch  # noqa: E402
from transformers import AutoModelForCausalLM, AutoTokenizer
from _run_guard import prepare_run, finish_run
from _readout import atomic_write_jsonl, resolve_model_path, first_token_id
from _patch_controls import MODES, control_vectors  # noqa: E402

# 2026-09 改强对比（见 04_patch.py 顶部说明）
SRC_COND = "cond2_gaming"
TGT_COND = "cond1_default"
SHORT = {"term_src": "真移植", "term_self": "自移植", "term_rand_delta": "等距离随机",
         "term_donor_delta": "等距离跨术语", "term_zero": "置零破坏对照"}


def term_pos_of(tok, prompt: str, term: str) -> int | None:
    enc = tok(prompt, add_special_tokens=False, return_offsets_mapping=True)
    low = prompt.lower()
    idx = max([low.rfind(f) for f in (term, term + "ed", term + "s", term + "ing")])
    if idx < 0:
        return None
    for pos, (s, e) in enumerate(enc["offset_mapping"]):
        if s <= idx < e:
            return pos
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--tag", default="patch-v2")
    ap.add_argument("--dataset", default=str(ROOT / "data/processed/dataset.jsonl"))
    ap.add_argument("--device", default="mps")
    ap.add_argument("--dtype", default="bfloat16", choices=["float32", "bfloat16"])
    ap.add_argument("--layers", default="0,4,8,12,16,20,24,27")
    ap.add_argument("--batch-size", type=int, default=6)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    dtype = {"float32": torch.float32, "bfloat16": torch.bfloat16}[args.dtype]
    model_path = resolve_model_path(args.model)
    tok = AutoTokenizer.from_pretrained(model_path, local_files_only=True)
    ds = [json.loads(l) for l in Path(args.dataset).read_text().splitlines() if l.strip()]
    by_key = {(d["term"], d["condition"]): d for d in ds}
    if len(by_key) != len(ds):
        raise ValueError("数据集有重复键")
    terms = sorted({d["term"] for d in ds})
    if args.limit:
        terms = terms[:args.limit]
    terms = [t for t in terms if (t, TGT_COND) in by_key and (t, SRC_COND) in by_key]
    terms = [t for t in terms if None not in
             (first_token_id(tok, by_key[t,TGT_COND]["cand_everyday"])[0],
              first_token_id(tok, by_key[t,TGT_COND]["cand_gaming"])[0])
             and first_token_id(tok, by_key[t,TGT_COND]["cand_everyday"])[0] !=
                 first_token_id(tok, by_key[t,TGT_COND]["cand_gaming"])[0]]
    if len(terms) < 2:
        raise ValueError("至少需要两个可用术语才能建立跨术语对照。")
    from transformers import AutoConfig
    config = AutoConfig.from_pretrained(model_path, local_files_only=True)
    n_layers = config.num_hidden_layers
    layers = sorted({int(x) for x in args.layers.split(",") if x.strip()})
    if not layers or min(layers) < 0 or max(layers) >= n_layers:
        raise ValueError("层号超出模型范围，请明确指定有效层。")
    outp = ROOT / "results/patching" / f"{args.tag}.jsonl"
    batches_dir = ROOT / "results/patching" / f"batches_{args.tag}"
    if batches_dir.exists() and any(batches_dir.glob("batch_*.jsonl")) and not outp.with_suffix(".run.json").exists():
        raise ValueError("旧批次没有 v2 指纹，请使用新 tag。")
    expected = [{"term":t,"layer":L,"mode":m,
                 "target_prompt":by_key[t,TGT_COND]["prompt"],
                 "source_prompt":by_key[t,SRC_COND]["prompt"],
                 "cand_everyday":by_key[t,TGT_COND]["cand_everyday"],
                 "cand_gaming":by_key[t,TGT_COND]["cand_gaming"]}
                for t in terms for L in layers for m in MODES]
    manifest = prepare_run(outp, expected, model_path,
        {"dtype":args.dtype,"device":args.device,"design":"answer-delta-v2","random_seed":0},
        __file__, key_fields=("term","layer","mode"))
    model = AutoModelForCausalLM.from_pretrained(model_path, dtype=dtype,
        low_cpu_mem_usage=True, local_files_only=True).to(args.device).eval()

    W_U = model.lm_head.weight.detach().to("cpu", torch.float32).T
    nw = model.model.norm.weight.detach().to("cpu", torch.float32)
    eps = getattr(model.config, "rms_norm_eps", 1e-6)

    def margin_from_logits(logits_row: torch.Tensor, e_id: int, g_id: int) -> float:
        """从**模型真实输出**的 logits 行读义项边际。

        ⚠️ 旧版从我们刚写入的 hidden 直接算（干预点=读数点，信号没经过下游计算），
        铁证是 term_zero 恒为 0。现在读 forward 的返回值。
        """
        return (logits_row[g_id] - logits_row[e_id]).item()

    def capture(prompt: str, layer: int | None = None, vec=None, pos: int | None = None):
        """跑一次前向；layer 不为空时在该层替换 pos 位置的激活。返回该层 hidden 列表。"""
        enc = tok(prompt, return_tensors="pt", add_special_tokens=False)["input_ids"].to(args.device)
        holder = {}

        def hook(module, inputs, output):
            hs = output[0] if isinstance(output, tuple) else output
            if vec is not None:
                hs = hs.clone()
                hs[0, pos] = vec.to(hs.dtype)
            if isinstance(output, tuple):
                return (hs,) + tuple(output[1:])
            return hs

        handle = None
        if layer is not None:
            handle = model.model.layers[layer].register_forward_hook(hook)
        try:
            with torch.no_grad():
                out = model(enc)          # 关键：保留真实输出
        finally:
            if handle is not None:
                handle.remove()
        return out.logits[0]              # (seq, vocab)，在 CPU 上算边际

    def capture_hidden(prompt: str, layer: int):
        """只抓某层的 hidden（不干预），供体向量用。"""
        enc = tok(prompt, return_tensors="pt", add_special_tokens=False)["input_ids"].to(args.device)
        holder = {}

        def hook(module, inputs, output):
            hs = output[0] if isinstance(output, tuple) else output
            holder["hs"] = hs.detach().clone()

        handle = model.model.layers[layer].register_forward_hook(hook)
        try:
            with torch.no_grad():
                model(enc)
        finally:
            handle.remove()
        return holder["hs"][0]

    batches_dir = ROOT / "results" / "patching" / f"batches_{args.tag}"
    batches_dir.mkdir(parents=True, exist_ok=True)
    done = set()
    for bf in sorted(batches_dir.glob("batch_*.jsonl")):
        for line in bf.read_text(encoding="utf-8").splitlines():
            if line.strip():
                done.add(json.loads(line)["term"])
    required_pairs = {(L, m) for L in layers for m in MODES}
    seen_pairs = defaultdict(set)
    for bf in sorted(batches_dir.glob("batch_*.jsonl")):
        for line in bf.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                seen_pairs[r["term"]].add((r["layer"], r["mode"]))
    if any(t not in terms or pairs != required_pairs for t, pairs in seen_pairs.items()):
        raise ValueError("历史批次单元不完整或不属于当前运行，请检查批次，不能按术语静默跳过。")
    if done:
        print(f"[{args.tag}] {len(done)} 个术语已有结果，跳过（可续跑）", flush=True)

    print(f"[{args.tag}] patching(HF) 层={layers} 术语={len(terms)}", flush=True)
    batch_rows: list[dict] = []
    batch_idx = len(list(batches_dir.glob("batch_*.jsonl")))
    gen = torch.Generator().manual_seed(0)
    t0 = time.time()

    def flush():
        nonlocal batch_rows, batch_idx
        if not batch_rows:
            return
        bf = batches_dir / f"batch_{batch_idx:03d}.jsonl"
        atomic_write_jsonl(bf, batch_rows)
        print(f"[{args.tag}] 落盘 {bf.name}（{len(batch_rows)} 行）", flush=True)
        batch_rows = []
        batch_idx += 1

    for i, term in enumerate(terms, 1):
        if term in done:
            continue
        rt, rs = by_key.get((term, TGT_COND)), by_key.get((term, SRC_COND))
        if not rt or not rs:
            continue
        e_id = first_token_id(tok, rt["cand_everyday"])[0]
        g_id = first_token_id(tok, rt["cand_gaming"])[0]
        if e_id == g_id:
            continue
        p_t, p_s = rt["prompt"], rs["prompt"]
        # 干预位 = 答案位（末位）：与 02_extract 的主指标同源
        pos_t = len(tok(p_t, add_special_tokens=False)["input_ids"]) - 1
        pos_s = len(tok(p_s, add_special_tokens=False)["input_ids"]) - 1
        if pos_t is None or pos_s is None:
            print(f"  跳过 {term}：定位失败", flush=True)
            continue

        base = margin_from_logits(capture(p_t)[pos_t].float().to("cpu"), e_id, g_id)

        donor_term = terms[(terms.index(term) + 1) % len(terms)]
        rd = by_key.get((donor_term, SRC_COND))
        pos_d = len(tok(rd["prompt"], add_special_tokens=False)["input_ids"]) - 1 if rd else None
        clean = margin_from_logits(capture(p_s)[pos_s].float().to("cpu"), e_id, g_id)

        for L in layers:
            src_vec = capture_hidden(p_s, L)[pos_s]
            original = capture_hidden(p_t, L)[pos_t]
            donor_vec = capture_hidden(rd["prompt"], L)[pos_d]
            # Seed per term/layer, so resuming does not change random controls.
            import hashlib
            seed = int(hashlib.sha256(f"{term}|{L}".encode()).hexdigest()[:8], 16)
            gen.manual_seed(seed)
            cand = control_vectors(original, src_vec, donor_vec, gen)

            for mode in MODES:
                vec = cand.get(mode)
                if vec is None:
                    continue
                after_logits = capture(p_t, L, vec=vec, pos=pos_t)
                after = margin_from_logits(after_logits[pos_t].float().to("cpu"), e_id, g_id)
                orig = original
                if mode == "term_self" and abs(after - base) > 0.05:
                    raise RuntimeError("自移植改变输出过大：先排查 hook 实现。")
                interv_dist = (vec.to(orig.dtype) - orig).norm().item()
                base_norm = orig.norm().item()
                batch_rows.append(dict(
                    term=term, layer=L, mode=mode,
                    design_version="answer-delta-v2", source_pos=pos_s, donor_pos=pos_d,
                    donor_term=donor_term, clean_margin=clean,
                    top1_after=tok.decode([int(after_logits[pos_t].argmax())]),
                    recovery=(after-base)/(clean-base) if abs(clean-base)>0.1 else None,
                    recovery_denominator=clean-base,
                    control_distance_matched=mode in ("term_src","term_rand_delta","term_donor_delta"),
                    margin=after, base_margin=base, shift=after - base,
                    interv_dist=interv_dist, base_norm=base_norm,
                    interv_dist_rel=interv_dist / max(1e-9, base_norm),
                    usable_layer=(L < n_layers - 1),
                    term_pos=pos_t,
                ))
        if i % 2 == 0 or i == len(terms):
            print(f"[{args.tag}] {i}/{len(terms)}  {time.time() - t0:.0f}s", flush=True)
        if len({r["term"] for r in batch_rows}) >= args.batch_size:
            flush()
    flush()

    all_rows = []
    for bf in sorted(batches_dir.glob("batch_*.jsonl")):
        for line in bf.read_text(encoding="utf-8").splitlines():
            if line.strip():
                all_rows.append(json.loads(line))
    outp = ROOT / "results" / "patching" / f"{args.tag}.jsonl"
    atomic_write_jsonl(outp, all_rows)
    finish_run(manifest, all_rows)
    print(f"[{args.tag}] 合写出 {outp.relative_to(ROOT)}  行数={len(all_rows)}", flush=True)

    agg = defaultdict(list)
    for r in all_rows:
        if r.get("usable_layer") is True and math.isfinite(r["shift"]):
            agg[(r["layer"], r["mode"])].append(r["shift"])
    print("\n原始位移（nats，越正越偏游戏义）")
    print(f"{'层':>4} " + "".join(f"{SHORT[m]:>10}" for m in MODES))
    for L in layers:
        print(f"{L:>4} " + "".join(
            f"{st.mean(agg[(L, m)]):>10.2f}" if agg.get((L, m)) else f"{'-':>10}" for m in MODES))
    print("仅报告描述性变化；置零是破坏对照，不以 shift 最大者判定机制。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
