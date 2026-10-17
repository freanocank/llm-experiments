#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""省内存版提取器 —— 给 14B 这种"权重就吃掉一半内存"的模型用。

## 为什么需要单独一个脚本

`02_extract_hf.py` 用 `output_hidden_states=True` 一次拿全部层的中间表示。
对 1.5B/7B 没问题，但 14B 在 48GB 机器上直接撞墙：

    MPS backend out of memory (allocated 26.08 GiB, max allowed 26.21 GiB)

14B 的 bf16 权重本身占 26GB，剩下不到 22GB 给激活；而
`output_hidden_states` 会把 49 层的表示同时留在显存里。

## 做法

不请求 hidden_states，改为**每层挂一个 forward hook**：
算完第 L 层就立刻把该层需要的两个位置（术语位/末位）**搬到 CPU** 并释放显存，
前向结束后显存里只剩权重。

代价：每个 hook 触发一次 CPU 搬运（49 次/单元），比原版慢，但内存安全。

## 与 02_extract_hf.py 的对齐

产物字段完全一致（含 `margin_readout` / `readout_pos` / `term_start` / `term_end` /
`decode_top1` 系列），所以分析脚本不用改。

用法：
    .venv/bin/python scripts/02_extract_big.py --model models/Qwen2.5-14B --tag exp224-14b
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
# 水位给到 0.75：14B 权重 26GB 必须放得下，且本脚本已逐层释放激活
os.environ["PYTORCH_MPS_HIGH_WATERMARK_RATIO"] = os.environ.get("MPS_WM_HIGH", "0.85")
os.environ["PYTORCH_MPS_LOW_WATERMARK_RATIO"] = os.environ.get("MPS_WM_LOW", "0.7")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

import torch  # noqa: E402
from transformers import AutoModelForCausalLM, AutoTokenizer  # noqa: E402

from _run_guard import prepare_run, finish_run
from _lens import check_lens_logits, make_lens_hf  # noqa: E402
from _readout import (  # noqa: E402
    atomic_write_jsonl,
    first_token_id,
    load_done_keys,
    preflight_candidates,
    resolve_model_path,
)
from _terms_util import find_term_span  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--dataset", default=str(ROOT / "data" / "processed" / "dataset.jsonl"))
    ap.add_argument("--device", default="mps")
    ap.add_argument("--trust-remote-code", action="store_true",
                    help="InternLM/GLM/Baichuan 等自带建模代码的模型必须加（审查 X6）")
    ap.add_argument("--dtype", default="bfloat16", choices=["float32", "bfloat16", "float16"])
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--layers-for-lens", default="", help="只对这几层做 logit lens，逗号分隔；空=每 2 层")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    manifest = prepare_run(
        ROOT / "results" / "baseline" / f"{args.tag}.jsonl",
        [json.loads(l) for l in Path(args.dataset).read_text().splitlines() if l.strip()][:args.limit or None],
        resolve_model_path(args.model), {"dtype": args.dtype, "device": args.device,
        "layers": args.layers_for_lens, "readout_version": "v2"}, __file__)
    dtype = {"float32": torch.float32, "bfloat16": torch.bfloat16,
             "float16": torch.float16}[args.dtype]
    out_dir = ROOT / "results" / "baseline"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{args.tag}.jsonl"

    records = [json.loads(l) for l in Path(args.dataset).read_text(encoding="utf-8").splitlines() if l.strip()]

    if args.limit:
        records = records[: args.limit]

    print(f"[{args.tag}] 省内存提取 | model={args.model} dtype={args.dtype} 单元={len(records)}", flush=True)
    t0 = time.time()
    model_path = resolve_model_path(args.model)
    tok = AutoTokenizer.from_pretrained(model_path, local_files_only=True,
                                            trust_remote_code=args.trust_remote_code)
    model = AutoModelForCausalLM.from_pretrained(
        model_path, dtype=dtype, low_cpu_mem_usage=True, local_files_only=True,
        trust_remote_code=args.trust_remote_code,
    ).to(args.device)
    model.eval()
    # ---- 跑前候选体检（审查 X5 / X7）----
    # Yi 那次是**跑完之后**从"首 token 2.8% vs 整词 89.4%"这种怪数反推出 bug 的，
    # 代价是一整轮 30 分钟的跑批。这个体检把发现提前到跑之前，
    # 并把结论**写进日志**（首 token 口径能不能用、要不要改整串口径）。
    _pf = preflight_candidates(tok, records)
    print(f"[{args.tag}] 跑前体检：两候选首 token 相同 {_pf['same_first_token']}/{_pf['n_pairs']}"
          f" | 字节回退 {_pf['byte_fallback_rate']:.1%}"
          f" | 多 token 候选 {_pf['multi_token_rate']:.1%} → {_pf['verdict']}", flush=True)
    if not _pf["first_token_usable"]:
        print(f"[{args.tag}] ⚠️ 该模型首 token 口径不可用，主指标 margin_readout 不可信；"
              f"请改用整串口径（scripts/16_wordlevel.py）。碰撞样例：{_pf['collision_examples']}",
              flush=True)
    n_layers = model.config.num_hidden_layers
    lens = make_lens_hf(model)
    print(f"[{args.tag}] 加载完成 {time.time()-t0:.0f}s | n_layers={n_layers}", flush=True)

    want_lens = ([int(x) for x in args.layers_for_lens.split(",") if x.strip()]
                 if args.layers_for_lens else list(range(1, n_layers + 1, 2)) + [n_layers])
    want_lens = sorted(set(want_lens) | {n_layers})
    if any(L < 1 or L > n_layers for L in want_lens):
        raise ValueError("lens 层号超出模型范围")

    rows, done = ([], set()) if args.force else load_done_keys(out_path)
    if rows:
        print(f"[{args.tag}] 已有 {len(rows)} 条，跳过（可续跑）", flush=True)

    def analyze(prompt: str, span) -> dict:
        """一次前向，用钩子把需要的层表示搬到 CPU，顺便算读数与层曲线。"""
        ids = tok(prompt, return_tensors="pt", add_special_tokens=False)["input_ids"].to(args.device)
        n = ids.shape[1]
        readout = n - 1

        grabbed: dict[int, torch.Tensor] = {}

        def make_hook(layer_idx: int):
            def hook(module, inputs, output):
                hs = output[0] if isinstance(output, tuple) else output
                # ⚠️ 这里**先留在 GPU 上**，不要逐层 .to("cpu")。
                # 逐层同步搬运会让每次前向从 0.34s 涨到 14.8s（实测 40 倍），
                # 因为每次 D2H 拷贝都会打断 MPS 流水线。
                # 只取需要的 1~2 个位置，显存占用可忽略（24 层 × 2 位置 × 5120 ≈ 1MB），
                # 前向结束后一次性搬到 CPU。
                idx = [readout] if span is None else [span[1], readout]
                grabbed[layer_idx] = hs[0, idx].detach()
                return None          # 不改动输出
            return hook

        handles = []
        for L in want_lens:
            # hook 挂在该层**输出**上：hidden_states[L] = 第 L-1 层的输出
            idx = min(L - 1, n_layers - 1)
            handles.append(model.model.layers[idx].register_forward_hook(make_hook(L)))
        try:
            with torch.no_grad():
                out = model(ids)
        finally:
            for h in handles:
                h.remove()
        logits = out.logits[0].float().to("cpu")
        # 一次性搬运（而不是每层搬一次）
        grabbed_cpu = {L: t.to("cpu", torch.float32) for L, t in grabbed.items()}
        grabbed.clear()
        # 末层重建自校验：hook 抓的是 block 输出（final norm 之前），
        # 用 lens 重建后必须能还原模型真实 logits；误差**逐单元记录**，
        # 不是只验第一条。误差超限会在这里抛错终止，不会写出坏产物。
        lens_err = check_lens_logits(lens(grabbed_cpu[n_layers][-1], already_normed=False),
                                     logits[readout], args.dtype)
        return {"grabbed": grabbed_cpu, "logits": logits, "n": n, "readout": readout,
                "lens_error": lens_err}

    for i, rec in enumerate(records, 1):
        if (rec["term"], rec["condition"]) in done:
            continue
        prompt = rec["prompt"]
        span = find_term_span(_TokWrapper(tok), prompt, rec["term"])
        res = analyze(prompt, span)
        logits, n, readout = res["logits"], res["n"], res["readout"]

        e_id, e_bad = first_token_id(tok, rec["cand_everyday"])
        g_id, g_bad = first_token_id(tok, rec["cand_gaming"])
        cand_ok = (e_id is not None and g_id is not None and e_id != g_id)

        margin_readout = ((logits[readout, g_id] - logits[readout, e_id]).item() if cand_ok else None)
        margin_term = None
        if span is not None and cand_ok:
            margin_term = (logits[span[1], g_id] - logits[span[1], e_id]).item()

        top_id = int(torch.argmax(logits[readout]))
        decode_top1 = tok.decode([top_id])

        lens_curve = []
        for L in want_lens:
            h = res["grabbed"].get(L)
            if h is None:
                lens_curve.append(float("nan"))
                continue
            row = h[1] if (span is not None and h.shape[0] > 1) else h[0]
            # Hook captures block output BEFORE final norm, including the last block.
            ll = lens(row, already_normed=False)
            lens_curve.append((ll[g_id] - ll[e_id]).item() if cand_ok else float("nan"))

        rows.append(dict(
            term=rec["term"], condition=rec["condition"], shift_type=rec["shift_type"],
            genre=rec["genre"], zh_first_char_distinct=rec["zh_first_char_distinct"],
            cand_everyday=rec["cand_everyday"], cand_gaming=rec["cand_gaming"],
            cand_first_token_bytebad=bool(e_bad or g_bad),
            margin_readout=margin_readout, margin_term=margin_term,
            margin_first_soft=None, margin_seq_norm=None,
            margin_by_layer=lens_curve, lens_layers=want_lens,
            prefix_ok_both=True, n_tok_everyday=None, n_tok_gaming=None,
            everyday_logprobs=None, gaming_logprobs=None,
            decode_top1=decode_top1,
            decode_top1_is_everyday=bool(cand_ok and top_id == e_id),
            decode_top1_is_gaming=bool(cand_ok and top_id == g_id),
            term_start=(span[0] if span else None), term_end=(span[1] if span else None),
            lens_error=res["lens_error"], readout_pos=readout,
            prompt_len=n, lens_probe=[],
        ))

        if i % 5 == 0 or i == len(records):
            el = time.time() - t0
            print(f"[{args.tag}] {i}/{len(records)}  {el:.0f}s  ({el/max(1,i):.1f}s/单元)", flush=True)
        # 14B：每个单元都清缓存。原来每 20 条清一次，实测在 500 条处 OOM
        # （allocated 27.97 GiB / max 28.08 GiB —— 差 108MB 就撞墙）
        import gc
        gc.collect()
        if torch.backends.mps.is_available():
            torch.mps.empty_cache()
        if i % 5 == 0:
            atomic_write_jsonl(out_path, rows)

    atomic_write_jsonl(out_path, rows)
    print(f"[{args.tag}] 写出 {out_path.relative_to(ROOT)}（{len(rows)} 条）", flush=True)
    _errs = [r["lens_error"] for r in rows if isinstance(r.get("lens_error"), float)]
    if _errs:
        print(f"[{args.tag}] 末层重建自校验（逐单元）：max|Δ|={max(_errs):.6g} "
              f"n={len(_errs)} tol={args.dtype}", flush=True)
    finish_run(manifest, rows)
    print(f"[{args.tag}] 完成，用时 {time.time()-t0:.0f}s", flush=True)
    return 0


class _TokWrapper:
    """把 HF tokenizer 包成 `find_term_span` 需要的 `to_str_tokens` 接口。"""
    def __init__(self, tok):
        self._t = tok

    def to_str_tokens(self, prompt: str):
        ids = self._t(prompt, add_special_tokens=False)["input_ids"]
        return [self._t.decode([i]) for i in ids]


if __name__ == "__main__":
    raise SystemExit(main())
