#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""大模型的 instruct 提取 —— chat 模板 + 逐层搬 CPU。

= `02_extract_instruct.py`（chat 模板、instruct 提示词格式）
  + `02_extract_big.py`（省内存：hook 只取需要的位置，末尾一次性搬 CPU）

为什么单独一个脚本：14B 权重 26GB，`output_hidden_states=True` 会撞 MPS 内存墙
（实测 `MPS backend out of memory: allocated 26.08 GiB, max allowed 26.21 GiB`）。

与 base 的可比性：**只比模式，绝对数字不可相减**（模型与提示词格式都变了）。

用法：
    .venv/bin/python scripts/02_extract_instruct_big.py \
        --model models/Qwen2.5-14B-Instruct --tag exp224-14b-instruct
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
os.environ["PYTORCH_MPS_HIGH_WATERMARK_RATIO"] = os.environ.get("MPS_WM_HIGH", "0.75")
os.environ["PYTORCH_MPS_LOW_WATERMARK_RATIO"] = os.environ.get("MPS_WM_LOW", "0.6")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

import torch  # noqa: E402
from transformers import AutoModelForCausalLM, AutoTokenizer  # noqa: E402

from _readout import (  # noqa: E402
    atomic_write_jsonl,
    first_token_id,
    load_done_keys,
    resolve_model_path,
)
from _terms_util import find_term_span  # noqa: E402
from _run_guard import prepare_run, finish_run
from prompts import instruct_prompt_from_record  # noqa: E402
from prompts import FRAME_EVERYDAY, FRAME_GAMING  # noqa: E402


class _W:
    def __init__(self, tok):
        self._t = tok

    def to_str_tokens(self, prompt: str):
        ids = self._t(prompt, add_special_tokens=False)["input_ids"]
        return [self._t.decode([i]) for i in ids]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--dataset", default=str(ROOT / "data" / "processed" / "dataset.jsonl"))
    ap.add_argument("--device", default="mps")
    ap.add_argument("--dtype", default="bfloat16", choices=["float32", "bfloat16", "float16"])
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    dtype = {"float32": torch.float32, "bfloat16": torch.bfloat16, "float16": torch.float16}[args.dtype]
    out_dir = ROOT / "results" / "baseline"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{args.tag}.jsonl"

    records = [json.loads(l) for l in Path(args.dataset).read_text(encoding="utf-8").splitlines() if l.strip()]
    if args.limit:
        records = records[: args.limit]

    print(f"[{args.tag}] instruct+省内存 提取 | {args.model} | 单元={len(records)}", flush=True)
    t0 = time.time()
    mp = resolve_model_path(args.model)
    tok = AutoTokenizer.from_pretrained(mp, local_files_only=True)
    for record in records:
        record["chat_prompt"] = instruct_prompt_from_record(record)
    manifest = prepare_run(out_path, records, mp,
        {"dtype": args.dtype, "device": args.device, "prompt_style": "instruct_chat_v2_frozen"}, __file__)
    model = AutoModelForCausalLM.from_pretrained(
        mp, dtype=dtype, low_cpu_mem_usage=True, local_files_only=True
    ).to(args.device)
    model.eval()
    print(f"[{args.tag}] 加载完成 {time.time()-t0:.0f}s | n_layers={model.config.num_hidden_layers}", flush=True)

    # 读数的层（logit lens 用）
    n_layers = model.config.num_hidden_layers
    lens_layers = sorted(set(list(range(1, n_layers + 1, 4)) + [n_layers]))

    rows, done = load_done_keys(out_path)
    if rows:
        print(f"[{args.tag}] 已有 {len(rows)} 条，跳过", flush=True)

    w = _W(tok)
    for i, rec in enumerate(records, 1):
        if (rec["term"], rec["condition"]) in done:
            continue
        prompt = rec["chat_prompt"]
        enc = tok.apply_chat_template([{"role": "user", "content": prompt}],
                                      add_generation_prompt=True, tokenize=True)
        ids = enc.input_ids if hasattr(enc, "input_ids") else enc
        ids_t = torch.tensor([ids], device=args.device)
        readout = len(ids) - 1

        span = find_term_span(w, prompt, rec["term"])
        with torch.no_grad():
            out = model(ids_t)
        logits = out.logits[0].float().to("cpu")

        e_id, e_bad = first_token_id(tok, rec["cand_everyday"])
        g_id, g_bad = first_token_id(tok, rec["cand_gaming"])
        cand_ok = e_id is not None and g_id is not None and e_id != g_id
        margin = ((logits[readout, g_id] - logits[readout, e_id]).item() if cand_ok else None)
        top_id = int(torch.argmax(logits[readout]))

        rows.append(dict(
            term=rec["term"], condition=rec["condition"], shift_type=rec["shift_type"],
            genre=rec["genre"], zh_first_char_distinct=rec["zh_first_char_distinct"],
            cand_everyday=rec["cand_everyday"], cand_gaming=rec["cand_gaming"],
            cand_first_token_bytebad=bool(e_bad or g_bad),
            margin_readout=margin, margin_term=None, margin_by_layer=[], lens_layers=[],
            decode_top1=tok.decode([top_id]),
            decode_top1_is_everyday=bool(cand_ok and top_id == e_id),
            decode_top1_is_gaming=bool(cand_ok and top_id == g_id),
            term_start=(span[0] if span else None), term_end=(span[1] if span else None),
            readout_pos=readout, prompt_len=len(ids),
            instruct=True, prompt_style="instruct_chat_v2_frozen", lens_probe=[],
        ))
        # P40：**每个单元后显式释放**。原先只在第 10 行的倍数 flush，
        # 而 `out` / `logits` / `grabbed` 的引用会留到下一轮循环才被覆盖，
        # MPS 的分配器就一路涨到 28GB 硬上限（实测跑到第 65 个单元就 OOM，
        # `PYTORCH_MPS_HIGH_WATERMARK_RATIO=0.0` 也没用——那个上限是硬编码的）。
        del out, logits, ids_t
        import gc as _gc
        _gc.collect()
        if args.device == "mps":
            torch.mps.empty_cache()
        if i % 10 == 0 or i == len(records):
            el = time.time() - t0
            print(f"[{args.tag}] {i}/{len(records)}  {el:.0f}s  ({el/max(1,i):.1f}s/单元)", flush=True)
            atomic_write_jsonl(out_path, rows)

    atomic_write_jsonl(out_path, rows)
    print(f"[{args.tag}] 写出 {out_path.relative_to(ROOT)}（{len(rows)} 条）", flush=True)
    finish_run(manifest, rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
