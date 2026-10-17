#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Instruct 模型提取 —— 实验 1（交接文档《交接-新增实验》）。

## 实际做法：**模型与提示词格式同时变了，只比模式**

条件内容仍然来自**冻结数据集**（`prompts.instruct_prompt_from_record` 只从
`rec["prompt"]` 里取术语表行，取不到就报错，不拿当前 `terms.py` 猜补），
但**提示词本身不是 base 那段补全式 prompt**，而是 chat 专用格式
（`prompts.build_prompt_instruct` 重建）。原因见该函数的说明：
base 的补全式 prompt 直接喂 chat 模型只有约 70% 中文率。

    msgs = [{"role": "user", "content": <chat 版 prompt>}]
    ids  = tok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=True)

所以：**不要把这里的产物说成"和 base 同格式"**——两者在「模型」和
「提示词格式」上**同时**不同，绝对数字**不能相减**，只能比方向与排序。

## 读数位要重新标定（交接文档的坑 1）

chat template 会在内容**之后**追加 `<|im_end|>\\n<|im_start|>assistant\\n`，
所以"最后一个 token"的位置变了。实测（1.5B-Instruct，176 token 的 prompt）：

    原始 prompt 末位      = 175（"："）
    chat 模板追加后末位   = 204（"assistant\\n" 的换行）
    → **答案位 = 末位 = len(ids) - 1**（模型在 assistant 开头之后立刻输出答案）

判据（交接文档要求给出标定依据）：抽样打印末尾 token 序列并核对。

## 术语位偏移（DSH003 修复：不再静默假设偏移 0）

`find_term_span` 返回的是 **prompt 文本自己的 token 坐标**；喂给模型的 chat 序列
前面还有一段模板前缀，术语 span 必须整体平移。平移量由 `_chat_span` 验证：
完整 prompt 的 token 序列必须在 chat 序列里 **有且仅有一处** 匹配，再平移并校验范围。
无匹配 / 重复匹配 / 越界一律 fail closed——默认把 `term_start/term_end/margin_term`
标成缺失并把原因写进 `term_span_reason`（`--strict-term-span` 时直接报错中止），
**绝不退回偏移 0**。旧实现 `chat_prefix_len()` 找不到匹配就 `return 0`，
会把术语位读错且不报错（P33 同类：读数落点错位，静默）。

## 与 base 的可比性

**绝对数字不能与 base 相减**（模型和格式同时变了）。只比"模式"：
效应方向、五类排序、命中率高低。产物里 `prompt_style=instruct_chat_v2_frozen`
就是用来标记这一点的。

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

from _chat_span import (  # noqa: E402
    resolve_chat_span,
    resolve_chat_span_or_missing,
)
from _lens import check_lens_logits, make_lens_hf  # noqa: E402
from _readout import (  # noqa: E402
    atomic_write_jsonl,
    first_token_id,
    load_done_keys,
    resolve_model_path,
)
from _run_guard import finish_run, prepare_run  # noqa: E402
from _terms_util import find_term_span, surface_forms  # noqa: E402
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
    ap.add_argument("--strict-term-span", action="store_true",
                    help="术语位无法唯一验证时立刻报错中止；默认是把该行的 "
                         "term_start/term_end/margin_term 标缺失并记录原因（都不猜偏移 0）")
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
    lens = make_lens_hf(model)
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
    probe_span0 = find_term_span(TokWrapper(tok), probe_prompt, records[0]["term"])
    probe_cs = resolve_chat_span_or_missing(tok, probe_prompt, probe_ids, probe_span0,
                                            expect_forms=surface_forms(records[0]["term"]))
    print(f"[{args.tag}] 术语位偏移（完整序列唯一匹配校验）：status={probe_cs.status} "
          f"offset={probe_cs.offset} span={probe_cs.span}"
          + (f"；{probe_cs.reason}" if not probe_cs.ok else ""), flush=True)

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
    resolver = resolve_chat_span if args.strict_term_span else resolve_chat_span_or_missing
    status_counts: dict[str, int] = {}
    missing_examples: list[str] = []
    for i, rec in enumerate(records, 1):
        if (rec["term"], rec["condition"]) in done:
            continue
        enc = tok.apply_chat_template([{"role": "user", "content": rec["chat_prompt"]}],
                                      add_generation_prompt=True, tokenize=True)
        ids = enc.input_ids if hasattr(enc, "input_ids") else enc
        ids_t = torch.tensor([ids], device=args.device)

        # 术语位置：先在模板前文本上定位，再补 chat 前缀偏移，使 term_start/term_end
        # 落在**真实输入序列**的下标上。偏移由 _chat_span 验证（完整 inner token 序列
        # 在 chat 序列里有且仅有一处）；验证不过就标缺失+原因，绝不退回偏移 0。
        span0 = find_term_span(w, rec["chat_prompt"], rec["term"])
        cs = resolver(tok, rec["chat_prompt"], ids, span0,
                      expect_forms=surface_forms(rec["term"]))
        span = cs.span
        status_counts[cs.status] = status_counts.get(cs.status, 0) + 1
        if not cs.ok and len(missing_examples) < 3:
            missing_examples.append(f"{rec['term']}/{rec['condition']}={cs.status}")
        readout = len(ids) - 1                      # 答案位

        with torch.no_grad():
            out = model(ids_t, output_hidden_states=True)
        logits = out.logits[0].float().to("cpu")
        # 末层重建自校验（与 base/instruct-big 提取器同一套）：hidden_states[-1] 是
        # final norm **之后**的表示，lens(already_normed=True) 必须还原真实 logits。
        # 逐单元记录而非只验第一条；误差超限会抛错终止，不会写出坏产物。
        lens_error = check_lens_logits(lens(out.hidden_states[-1][0, readout], already_normed=True),
                                       logits[readout], args.dtype)

        e_id, e_bad = first_token_id(tok, rec["cand_everyday"])
        g_id, g_bad = first_token_id(tok, rec["cand_gaming"])
        cand_ok = e_id is not None and g_id is not None and e_id != g_id
        margin_readout = ((logits[readout, g_id] - logits[readout, e_id]).item() if cand_ok else None)
        # 术语位读数（探针）：与 base 提取器同定义 —— 取术语**末** token 位置的 logits
        margin_term = ((logits[span[1], g_id] - logits[span[1], e_id]).item()
                       if (span is not None and cand_ok) else None)

        top_id = int(torch.argmax(logits[readout]))
        rows.append(dict(
            term=rec["term"], condition=rec["condition"], shift_type=rec["shift_type"],
            genre=rec["genre"], zh_first_char_distinct=rec["zh_first_char_distinct"],
            cand_everyday=rec["cand_everyday"], cand_gaming=rec["cand_gaming"],
            cand_first_token_bytebad=bool(e_bad or g_bad),
            margin_readout=margin_readout, margin_term=margin_term,
            margin_by_layer=[], lens_layers=[],
            decode_top1=tok.decode([top_id]),
            decode_top1_is_everyday=bool(cand_ok and top_id == e_id),
            decode_top1_is_gaming=bool(cand_ok and top_id == g_id),
            term_start=(span[0] if span else None), term_end=(span[1] if span else None),
            term_span_status=cs.status, term_span_reason=cs.reason,
            term_span_offset=cs.offset,
            lens_error=lens_error,
            readout_pos=readout, prompt_len=len(ids),
            prompt_style="instruct_chat_v2_frozen",   # 记录提示词格式（第二个变量）
            chat_template=True, lens_probe=[],
        ))
        if i % 20 == 0 or i == len(records):
            el = time.time() - t0
            print(f"[{args.tag}] {i}/{len(records)}  {el:.0f}s  ({el/max(1,i):.2f}s/单元)", flush=True)
            atomic_write_jsonl(out_path, rows)

    atomic_write_jsonl(out_path, rows)
    processed = sum(status_counts.values())
    bad = {k: v for k, v in sorted(status_counts.items()) if k != "ok"}
    if bad:
        print(f"[{args.tag}] ⚠️ 本轮 {processed} 条里术语位未通过唯一验证 {sum(bad.values())} 条：{bad}；"
              f"这些行的 term_start/term_end/margin_term 为 None，原因见 term_span_reason"
              f"（示例 {missing_examples}）", flush=True)
    else:
        print(f"[{args.tag}] ✅ 本轮 {processed} 条术语位全部通过 chat 序列唯一匹配验证", flush=True)
    print(f"[{args.tag}] 写出 {out_path.relative_to(ROOT)}（{len(rows)} 条）", flush=True)
    finish_run(manifest, rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
