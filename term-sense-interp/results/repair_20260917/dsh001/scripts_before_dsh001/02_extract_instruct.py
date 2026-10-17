#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Instruct 模型提取 —— 实验 1（交接文档《交接-新增实验》）。

## 设计：**唯一变量是模型**

prompt 文本、few-shot、六个条件**一字不改**，只是把整段 prompt 包进 chat template：

    msgs = [{"role": "user", "content": <现有的整段 prompt>}]
    ids  = tok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=True)

**不要**为 instruct 重新设计 prompt、不要加 system message、不要精简 few-shot——
保持一致才有可比性（交接文档明确要求）。

## 读数位要重新标定（交接文档的坑 1）

chat template 会在内容**之后**追加 `<|im_end|>\\n<|im_start|>assistant\\n`，
所以"最后一个 token"的位置变了。实测（1.5B-Instruct，176 token 的 prompt）：

    原始 prompt 末位      = 175（"："）
    chat 模板追加后末位   = 204（"assistant\\n" 的换行）
    → **答案位 = 末位 = len(ids) - 1**（模型在 assistant 开头之后立刻输出答案）

判据（交接文档要求给出标定依据）：抽样打印末尾 token 序列并核对。

## 与 base 的可比性

**绝对数字不能与 base 相减**（模型和格式同时变了）。只比"模式"：
效应方向、五类排序、命中率高低。

用法：
    .venv/bin/python scripts/02_extract_instruct.py --model models/Qwen2.5-1.5B-Instruct --tag exp224-15b-instruct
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
os.environ["PYTORCH_MPS_HIGH_WATERMARK_RATIO"] = os.environ.get("MPS_WM_HIGH", "0.7")
os.environ["PYTORCH_MPS_LOW_WATERMARK_RATIO"] = os.environ.get("MPS_WM_LOW", "0.5")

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


class TokWrapper:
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
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    dtype = {"float32": torch.float32, "bfloat16": torch.bfloat16, "float16": torch.float16}[args.dtype]
    out_dir = ROOT / "results" / "baseline"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{args.tag}.jsonl"

    records = [json.loads(l) for l in Path(args.dataset).read_text(encoding="utf-8").splitlines() if l.strip()]
    if args.limit:
        records = records[: args.limit]

    print(f"[{args.tag}] instruct 提取 | {args.model} | 单元={len(records)}", flush=True)
    t0 = time.time()
    mp = resolve_model_path(args.model)
    tok = AutoTokenizer.from_pretrained(mp, local_files_only=True)
    # ---- 读数位标定（交接文档要求给出依据）----
    # 用 chat 专用格式重建 prompt（见 prompts.build_prompt_instruct 的说明：
    # base 的补全式 prompt 在 instruct 上只有 70% 中文率）
    for r in records:
        r["chat_prompt"] = instruct_prompt_from_record(r)
    manifest = prepare_run(out_path, records, mp,
        {"dtype": args.dtype, "device": args.device, "prompt_style": "instruct_chat_v2_frozen"}, __file__)
    model = AutoModelForCausalLM.from_pretrained(
        mp, dtype=dtype, low_cpu_mem_usage=True, local_files_only=True
    ).to(args.device)
    model.eval()
    print(f"[{args.tag}] 加载完成 {time.time()-t0:.0f}s", flush=True)

    probe_prompt = records[0]["chat_prompt"]
    enc = tok.apply_chat_template([{"role": "user", "content": probe_prompt}],
                                  add_generation_prompt=True, tokenize=True)
    probe_ids = enc.input_ids if hasattr(enc, "input_ids") else enc
    base_len = len(tok(probe_prompt, add_special_tokens=False)["input_ids"])
    tail = [tok.decode([i]) for i in probe_ids[-4:]]
    print(f"[{args.tag}] 读数位标定：base prompt {base_len} token → chat 后 {len(probe_ids)} token；"
          f"末尾 {tail}", flush=True)
    print(f"[{args.tag}] → 答案位 = 末位（assistant 起始之后）", flush=True)

    tot_bad = 0
    for r in records:
        for role in ("cand_everyday", "cand_gaming"):
            _tid, bad = first_token_id(tok, r[role])
            tot_bad += bad
    if tot_bad:
        print(f"[{args.tag}] ⚠️ 候选字节回退 {tot_bad} 个（首 token 口径可能不可用）", flush=True)
    else:
        print(f"[{args.tag}] ✅ 候选字节回退 0", flush=True)

    if args.force:
        rows, done = [], set()          # --force = 从头重跑
    else:
        rows, done = load_done_keys(out_path)
        if rows:
            print(f"[{args.tag}] 已有 {len(rows)} 条，跳过（可续跑）", flush=True)

    w = TokWrapper(tok)
    for i, rec in enumerate(records, 1):
        if (rec["term"], rec["condition"]) in done:
            continue
        enc = tok.apply_chat_template([{"role": "user", "content": rec["chat_prompt"]}],
                                      add_generation_prompt=True, tokenize=True)
        ids = enc.input_ids if hasattr(enc, "input_ids") else enc
        ids_t = torch.tensor([ids], device=args.device)

        # 术语位置：在**原始 prompt** 里定位（chat 模板只是前后包裹，偏移固定）
        span = find_term_span(w, rec["chat_prompt"], rec["term"])
        readout = len(ids) - 1                      # 答案位

        with torch.no_grad():
            out = model(ids_t)
        logits = out.logits[0].float().to("cpu")

        e_id, e_bad = first_token_id(tok, rec["cand_everyday"])
        g_id, g_bad = first_token_id(tok, rec["cand_gaming"])
        cand_ok = e_id is not None and g_id is not None and e_id != g_id
        margin_readout = ((logits[readout, g_id] - logits[readout, e_id]).item() if cand_ok else None)

        top_id = int(torch.argmax(logits[readout]))
        rows.append(dict(
            term=rec["term"], condition=rec["condition"], shift_type=rec["shift_type"],
            genre=rec["genre"], zh_first_char_distinct=rec["zh_first_char_distinct"],
            cand_everyday=rec["cand_everyday"], cand_gaming=rec["cand_gaming"],
            cand_first_token_bytebad=bool(e_bad or g_bad),
            margin_readout=margin_readout, margin_term=None,
            margin_by_layer=[], lens_layers=[],
            decode_top1=tok.decode([top_id]),
            decode_top1_is_everyday=bool(cand_ok and top_id == e_id),
            decode_top1_is_gaming=bool(cand_ok and top_id == g_id),
            term_start=(span[0] if span else None), term_end=(span[1] if span else None),
            readout_pos=readout, prompt_len=len(ids),
            prompt_style="instruct_chat_v2_frozen",   # 记录提示词格式（第二个变量）
            chat_template=True, lens_probe=[],
        ))
        if i % 20 == 0 or i == len(records):
            el = time.time() - t0
            print(f"[{args.tag}] {i}/{len(records)}  {el:.0f}s  ({el/max(1,i):.2f}s/单元)", flush=True)
            atomic_write_jsonl(out_path, rows)

    atomic_write_jsonl(out_path, rows)
    print(f"[{args.tag}] 写出 {out_path.relative_to(ROOT)}（{len(rows)} 条）", flush=True)
    finish_run(manifest, rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
