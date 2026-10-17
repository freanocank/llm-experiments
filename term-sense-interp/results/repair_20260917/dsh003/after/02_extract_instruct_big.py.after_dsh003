#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""大模型的 instruct 提取 —— chat 模板 + 逐层搬 CPU。

= `02_extract_instruct.py`（chat 模板、instruct 提示词格式）
  + `02_extract_big.py`（省内存：hook 只取需要的位置，末尾一次性搬 CPU）

为什么单独一个脚本：14B 权重 26GB，`output_hidden_states=True` 会撞 MPS 内存墙
（实测 `MPS backend out of memory: allocated 26.08 GiB, max allowed 26.21 GiB`）。

与 base 的可比性：**只比模式，绝对数字不可相减**（模型与提示词格式都变了）。

## 术语位偏移（DSH003 修复：不再静默假设偏移 0）

`find_term_span` 返回的是 prompt 文本自己的 token 坐标，chat 序列前面还有模板前缀，
必须整体平移。平移量由 `_chat_span` 验证：完整 prompt 的 token 序列必须在 chat 序列里
**有且仅有一处** 匹配，再平移并校验范围。无匹配 / 重复匹配 / 越界一律 fail closed——
默认把 `term_start/term_end/margin_term` 标成缺失并把原因写进 `term_span_reason`
（`--strict-term-span` 时直接报错中止），**绝不退回偏移 0**。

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
from prompts import FRAME_EVERYDAY, FRAME_GAMING  # noqa: E402
from prompts import instruct_prompt_from_record  # noqa: E402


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
    lens = make_lens_hf(model)
    print(f"[{args.tag}] 加载完成 {time.time()-t0:.0f}s | n_layers={model.config.num_hidden_layers}", flush=True)

    # 读数的层（logit lens 用）
    n_layers = model.config.num_hidden_layers
    lens_layers = sorted(set(list(range(1, n_layers + 1, 4)) + [n_layers]))

    rows, done = load_done_keys(out_path)
    if rows:
        print(f"[{args.tag}] 已有 {len(rows)} 条，跳过", flush=True)

    w = _W(tok)
    resolver = resolve_chat_span if args.strict_term_span else resolve_chat_span_or_missing
    status_counts: dict[str, int] = {}
    missing_examples: list[str] = []
    for i, rec in enumerate(records, 1):
        if (rec["term"], rec["condition"]) in done:
            continue
        prompt = rec["chat_prompt"]
        enc = tok.apply_chat_template([{"role": "user", "content": prompt}],
                                      add_generation_prompt=True, tokenize=True)
        ids = enc.input_ids if hasattr(enc, "input_ids") else enc
        ids_t = torch.tensor([ids], device=args.device)
        readout = len(ids) - 1

        # 术语位：文本 span 必须整体平移到 chat 序列，偏移要**唯一可验证**
        # （_chat_span）；验证不过就标缺失+原因，绝不退回偏移 0。
        span0 = find_term_span(w, prompt, rec["term"])
        cs = resolver(tok, prompt, ids, span0, expect_forms=surface_forms(rec["term"]))
        span = cs.span
        status_counts[cs.status] = status_counts.get(cs.status, 0) + 1
        if not cs.ok and len(missing_examples) < 3:
            missing_examples.append(f"{rec['term']}/{rec['condition']}={cs.status}")
        with torch.no_grad():
            # ⚠️ 这里**不能**用 output_hidden_states=True：14B 会把每一层的完整
            # (seq, d_model) 都留在显存里，直接撞 MPS 墙（本脚本存在的全部理由）。
            # 改成只在 final norm 上挂一个 hook，且只取末位那一个向量。
            grabbed_norm: list[torch.Tensor] = []

            def _norm_hook(module, inputs, output):
                h = output[0] if isinstance(output, tuple) else output
                grabbed_norm.append(h[0, readout].detach())
                return None

            _h = model.model.norm.register_forward_hook(_norm_hook)
            try:
                out = model(ids_t)
            finally:
                _h.remove()
        logits = out.logits[0].float().to("cpu")
        # 末层重建自校验（逐单元）：model.model.norm 的输出就是喂给 lm_head 的表示，
        # lens(already_normed=True) 必须还原真实 logits；超限抛错终止，不写坏产物。
        if not grabbed_norm:
            raise RuntimeError("final norm hook 没抓到表示，末层自校验无法进行。")
        lens_error = check_lens_logits(lens(grabbed_norm[0], already_normed=True),
                                       logits[readout], args.dtype)
        grabbed_norm.clear()

        e_id, e_bad = first_token_id(tok, rec["cand_everyday"])
        g_id, g_bad = first_token_id(tok, rec["cand_gaming"])
        cand_ok = e_id is not None and g_id is not None and e_id != g_id
        margin = ((logits[readout, g_id] - logits[readout, e_id]).item() if cand_ok else None)
        margin_term = ((logits[span[1], g_id] - logits[span[1], e_id]).item()
                       if (span is not None and cand_ok) else None)
        top_id = int(torch.argmax(logits[readout]))

        rows.append(dict(
            term=rec["term"], condition=rec["condition"], shift_type=rec["shift_type"],
            genre=rec["genre"], zh_first_char_distinct=rec["zh_first_char_distinct"],
            cand_everyday=rec["cand_everyday"], cand_gaming=rec["cand_gaming"],
            cand_first_token_bytebad=bool(e_bad or g_bad),
            margin_readout=margin, margin_term=margin_term, margin_by_layer=[], lens_layers=[],
            decode_top1=tok.decode([top_id]),
            decode_top1_is_everyday=bool(cand_ok and top_id == e_id),
            decode_top1_is_gaming=bool(cand_ok and top_id == g_id),
            term_start=(span[0] if span else None), term_end=(span[1] if span else None),
            term_span_status=cs.status, term_span_reason=cs.reason,
            term_span_offset=cs.offset, lens_error=lens_error,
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
