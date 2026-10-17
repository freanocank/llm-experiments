#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""大模型的提取脚本（原生 transformers 版）。

## 为什么不复用 02_extract.py

`02_extract.py` 用 TransformerLens 加载模型：它会先把 HuggingFace 权重读进内存，
再转换成自己的格式，峰值接近两倍权重。1.5B 没问题（约 6GB），
但 7B 在这个环节**会被静默杀掉**（没有 traceback，进程直接消失，退出码非 0）。
实测原生 transformers 加载 7B 只需 17 秒、约 15GB（bf16），完全正常。

所以这个脚本绕开 TransformerLens，只用 transformers + 手写 hook：
    - 用 `output_hidden_states=True` 一次拿到全部层残差
    - 用 `register_forward_hook` 做 activation patching
    - logit lens 复用 `_lens.py` 的 CPU 实现

## 与 02_extract.py 的对应关系

产物字段完全一致，所以 02b_neutral.py / 05_onset_analysis.py / demo_layers.py 不用改。

用法：
    .venv/bin/python scripts/02_extract_hf.py --model Qwen/Qwen2.5-7B --tag qwen2.5-7b
    .venv/bin/python scripts/02_extract_hf.py --model Qwen/Qwen2.5-7B --limit 4 --tag smoke7b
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
# 允许 MPS 使用更多显存/统一内存，否则 7B 在前向时会因为水位限制被拒
# 水位上限：0.6 = 最多用 60% 内存，留足余量给系统（0.0 会关掉护栏并拖垮整机）
# MPS 内存水位：高 0.6 / 低 0.4（低必须小于高，否则 torch 会报 invalid ratio）。
# 直接赋值而不是 setdefault —— shell 里若残留 0.0 或其他值会拖垮整机。
os.environ["PYTORCH_MPS_HIGH_WATERMARK_RATIO"] = os.environ.get("MPS_WM_HIGH", "0.6")
os.environ["PYTORCH_MPS_LOW_WATERMARK_RATIO"] = os.environ.get("MPS_WM_LOW", "0.4")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

import torch  # noqa: E402

from _run_guard import prepare_run, finish_run
from _lens import check_lens_logits
from _readout import (  # noqa: E402
    atomic_write_jsonl,
    first_token_id,
    load_done_keys,
    preflight_candidates,
    resolve_model_path,
)
from transformers import AutoModelForCausalLM, AutoTokenizer  # noqa: E402

from _terms_util import find_term_index  # noqa: E402

DTYPES = {"float32": torch.float32, "bfloat16": torch.bfloat16, "float16": torch.float16}


class Lens:
    """CPU 侧手算 logit lens，避免设备/精度问题。

    与 `_lens.py` 的 make_lens 等价，只是参数从 HF 模型上取。
    """

    def __init__(self, model, eps: float = 1e-6):
        self.W_U = model.lm_head.weight.detach().to("cpu", torch.float32).T  # (d_model, d_vocab)
        self.ln_w = model.model.norm.weight.detach().to("cpu", torch.float32)
        self.eps = eps

    def __call__(self, resid: torch.Tensor, *, already_normed: bool = False) -> torch.Tensor:
        """already_normed=True 时跳过 RMSNorm。

        为什么需要这个开关：HF 的 `output_hidden_states[-1]` 是**已经过 final norm**
        的表示（就是喂给 lm_head 的那个），再归一化一次就错了——实测 max|Δ| 从
        0.046 恶化到 11.5。中间的 hidden_states[i] 才是未归一化的残差流。
        """
        x = resid.detach().to("cpu", torch.float32)
        if x.ndim == 2:
            x = x[-1]
        if not already_normed:
            x = x * torch.rsqrt(x.pow(2).mean(-1, keepdim=True) + self.eps)
            x = x * self.ln_w
        return x @ self.W_U


def continuation_ids(tok, prefix: str, full: str) -> list[int]:
    p = tok(prefix, add_special_tokens=False)["input_ids"]
    f = tok(full, add_special_tokens=False)["input_ids"]
    return f[len(p):] if f[: len(p)] == p else []


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen2.5-7B",
                    help="HF repo id 或本地 snapshot 路径（本地路径更快、不用联网）")
    ap.add_argument("--offline", action="store_true", default=True,
                    help="只用本地缓存，避免 tokenizer 之类的联网抖动")
    ap.add_argument("--tag", default="qwen2.5-7b")
    ap.add_argument("--dataset", default=str(ROOT / "data" / "processed" / "dataset.jsonl"))
    ap.add_argument("--device", default="mps")
    ap.add_argument("--trust-remote-code", action="store_true",
                    help="InternLM/GLM/Baichuan 等自带建模代码的模型必须加（审查 X6）")
    ap.add_argument("--dtype", default="bfloat16", choices=list(DTYPES))
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--force", action="store_true",
                    help="允许覆盖行数不同的同名结果 / 忽略已有结果重跑")
    ap.add_argument("--save-resid", action="store_true", help="存残差（当前版本暂不落盘）")
    args = ap.parse_args()

    out_dir = ROOT / "results" / "baseline"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{args.tag}.jsonl"
    records = [json.loads(l) for l in
               Path(args.dataset).read_text(encoding="utf-8").splitlines() if l.strip()]

    args.model = resolve_model_path(args.model)
    if args.limit:
        records = records[:args.limit]
    if not records:
        raise ValueError("没有输入记录")
    manifest = prepare_run(out_path, records, args.model,
        {"dtype": args.dtype, "device": args.device, "readout_version": "v2"}, __file__)
    tok = AutoTokenizer.from_pretrained(args.model, local_files_only=True,
                                       trust_remote_code=args.trust_remote_code)
    if args.save_resid:
        raise ValueError("此入口不保存 residual，不能静默忽略 --save-resid。")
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
    if args.limit:
        records = records[: args.limit]

    print(f"[{args.tag}] 原生 transformers 提取 | device={args.device} dtype={args.dtype} "
          f"| 单元数={len(records)}", flush=True)
    t0 = time.time()
    tok = AutoTokenizer.from_pretrained(args.model, local_files_only=args.offline,
                                        trust_remote_code=args.trust_remote_code)
    model = AutoModelForCausalLM.from_pretrained(
        args.model, dtype=DTYPES[args.dtype], low_cpu_mem_usage=True,
        local_files_only=args.offline,
        trust_remote_code=args.trust_remote_code,
    ).to(args.device)
    model.eval()
    n_layers = model.config.num_hidden_layers
    lens = Lens(model, eps=getattr(model.config, "rms_norm_eps", 1e-6))
    print(f"[{args.tag}] 加载完成 {time.time() - t0:.0f}s | n_layers={n_layers} "
          f"d_model={model.config.hidden_size}", flush=True)

    def forward(prompt: str):
        ids = tok(prompt, return_tensors="pt", add_special_tokens=False)["input_ids"].to(args.device)
        with torch.no_grad():
            out = model(ids, output_hidden_states=True)
        # hidden_states[0] = embedding 输出；hidden_states[i+1] = 第 i 层 block 的输出
        return ids, out

    _, probe_out = forward(records[0]["prompt"])
    lens_error = check_lens_logits(
        lens(probe_out.hidden_states[-1][0, -1], already_normed=True),
        probe_out.logits[0, -1], args.dtype)
    del probe_out
    print(f"lens 自校验 max|差|={lens_error:.6g}", flush=True)
    if args.force:
        rows, done_keys = [], set()      # --force = 从头重跑，不能沿用已载入的行
    else:
        rows, done_keys = load_done_keys(out_path)
        if rows:
            print(f"[{args.tag}] 已有 {len(rows)} 条，跳过（可续跑）", flush=True)

    for i, rec in enumerate(records, 1):
        if (rec["term"], rec["condition"]) in done_keys and not args.force:
            continue
        prompt = rec["prompt"]
        ids, out = forward(prompt)
        n_tok = ids.shape[1]
        logits = out.logits[0].float()
        # 末层重建自校验**逐单元**记录（不是只验第一条）：hidden_states[-1] 即
        # final norm 之后的表示，lens(already_normed=True) 必须还原真实 logits。
        row_lens_error = check_lens_logits(
            lens(out.hidden_states[-1][0, -1], already_normed=True),
            logits[n_tok - 1], args.dtype)

        # ---- 候选整串 logP（逐 token，供 `everyday_logprobs/gaming_logprobs` 留存）----
        # 这里**不再**写 `prompt + " " + cand`（那是历史 bug：候选前多一个空格，
        # token 序列被切错）。现在用 `continuation_ids` 做分词边界校验，
        # 只把**候选本身**的 token 追加到 prompt 后面。
        n_tok_everyday = n_tok_gaming = 0
        lp_everyday, lp_gaming = [], []
        for role, cand in (("everyday", rec["cand_everyday"]), ("gaming", rec["cand_gaming"])):
            full = prompt + cand
            cids = continuation_ids(tok, prompt, full)
            if not cids:
                continue
            f_ids = tok(full, return_tensors="pt", add_special_tokens=False)["input_ids"].to(args.device)
            with torch.no_grad():
                f_out = model(f_ids)
            f_logits = f_out.logits[0].float()
            lps = []
            for j, tid in enumerate(cids):
                pos = n_tok - 1 + j
                if pos >= f_logits.shape[0]:
                    break
                lps.append(torch.log_softmax(f_logits[pos], dim=-1)[tid].item())
            if role == "everyday":
                n_tok_everyday, lp_everyday = len(lps), lps
            else:
                n_tok_gaming, lp_gaming = len(lps), lps

        # ⚠️ **本脚本不再算 `margin_first_soft` / `margin_seq_norm`**。
        # 历史 `exp224*.jsonl` 里这两个字段是用 `prompt + " " + cand` 算的，
        # 候选前面凭空多一个空格、token 序列被切错，那两个历史值不可引用。
        # "整串/整词 logP" 这套口径统一由 `16_wordlevel.py`（`margin_word*`）负责——
        # 它才有候选分词边界检查与字节回退体检。四个提取器
        # （base/instruct × 普通/big）因此字段完全一致，可以逐字段对拍
        # （`25_dsh_compare_extract.py --strict`）。
        margin_first_soft = None
        margin_seq_norm = None

        # ---- 候选首 token（后面多处要用，先算一次）----
        e_id, e_bad = first_token_id(tok, rec["cand_everyday"])
        g_id, g_bad = first_token_id(tok, rec["cand_gaming"])
        e0, g0 = ([e_id] if e_id is not None else []), ([g_id] if g_id is not None else [])
        cand_ok = bool(e0 and g0 and e0[0] != g0[0])

        # ---- 术语定位 ----
        # span = (首 token, 末 token)。术语位读数用**末 token**（见 _terms_util 说明）；
        # 产物只保留语义明确的 term_start / term_end 两个字段——
        # 旧版还额外写过一个 `term_pos`，01/02 两个脚本对它的定义不一致
        # （一处是首 token、一处是末 token），是这轮修掉的隐患。
        span = find_term_span_hf(tok, prompt, rec["term"])
        term_start, term_end = (span if span else (None, None))

        # ---- 主指标：末位读数（答案位）----
        # 提示词结构 = 上下文 + 术语 + 答案引出语，末位就是"译文首字"的位置。
        readout_pos = n_tok - 1
        margin_readout = ((logits[readout_pos, g0[0]] - logits[readout_pos, e0[0]]).item()
                          if cand_ok else None)

        # ---- 术语位读数（探针，保留供对比）----
        margin_term = None
        if term_end is not None and cand_ok:
            margin_term = (logits[term_end, g0[0]] - logits[term_end, e0[0]]).item()

        # ---- 真实解码指标（读末位）----
        top_id = int(torch.argmax(logits[readout_pos]))
        decode_top1 = tok.decode([top_id])
        decode_top1_is_everyday = bool(cand_ok and top_id == e0[0])
        decode_top1_is_gaming = bool(cand_ok and top_id == g0[0])

        # ---- 逐层 logit lens ----
        hs = out.hidden_states  # 长度 n_layers+1；hs[l] = 第 l 层 block 的输出
        margin_by_layer = []
        for l in range(1, len(hs)):
            if cand_ok:
                # 最后一项是 final norm 之后、直接喂给 lm_head 的表示，不能再归一化
                ll = lens(hs[l][0, -1], already_normed=(l == len(hs) - 1))
                margin_by_layer.append((ll[g0[0]] - ll[e0[0]]).item())
            else:
                margin_by_layer.append(float("nan"))
        # 层号必须跟着曲线一起写出来，否则拿不到"这条曲线对应哪些层"
        # （`02_extract_big.py` 是抽样层，两侧对拍时要按层号取交集）。
        lens_layers = list(range(1, len(hs)))

        rows.append(dict(
            term=rec["term"], condition=rec["condition"], shift_type=rec["shift_type"],
            genre=rec["genre"], zh_first_char_distinct=rec["zh_first_char_distinct"],
            cand_everyday=rec["cand_everyday"], cand_gaming=rec["cand_gaming"],
            margin_first_soft=margin_first_soft,
            margin_term=margin_term,
            margin_readout=margin_readout,
            readout_pos=readout_pos,
            margin_seq_norm=margin_seq_norm,
            margin_by_layer=margin_by_layer, lens_layers=lens_layers,
            prefix_ok_both=bool(n_tok_everyday and n_tok_gaming),
            n_tok_everyday=n_tok_everyday, n_tok_gaming=n_tok_gaming,
            everyday_logprobs=lp_everyday, gaming_logprobs=lp_gaming,
            decode_top1=decode_top1,
            decode_top1_is_everyday=decode_top1_is_everyday,
            decode_top1_is_gaming=decode_top1_is_gaming,
            term_start=term_start, term_end=term_end, prompt_len=n_tok,
            lens_error=row_lens_error, lens_probe=[],
        ))

        if i % 20 == 0 or i == len(records):
            atomic_write_jsonl(out_path, rows)
            el = time.time() - t0
            print(f"[{args.tag}] {i}/{len(records)}  {el:.0f}s  ({el / i:.2f}s/单元)", flush=True)

    atomic_write_jsonl(out_path, rows)
    (out_dir / f"{args.tag}_meta.json").write_text(json.dumps({
        "model": args.model, "device": args.device, "dtype": args.dtype,
        "n_layers": n_layers, "units": len(rows), "loader": "transformers",
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[{args.tag}] 写出 {out_path.relative_to(ROOT)}", flush=True)

    finish_run(manifest, rows)
    return 0


def find_term_span_hf(tok, prompt: str, term: str) -> tuple[int, int] | None:
    """HF 版术语定位：返回 (首 token, 末 token)，取**最后一次**出现。

    修了两处：
    - 取最后一次出现（旧版虽然用了 rfind，但只覆盖首 token，术语是
      "snowball" 这种多 sub-token 时会读到半个词）
    - 覆盖术语的全部 sub-token，返回末 token 作为读数位
    """
    enc = tok(prompt, add_special_tokens=False, return_offsets_mapping=True)
    low = prompt.lower()
    from _terms_util import surface_forms
    idx = -1
    for f in surface_forms(term):
        j = low.rfind(f.lower())
        if j > idx:
            idx = j
            match = f.lower()
    if idx < 0:
        return None
    end_char = idx + len(match)
    positions = [pos for pos, (s, e) in enumerate(enc["offset_mapping"]) if s < end_char and e > idx]
    if not positions:
        return None
    return positions[0], positions[-1]


if __name__ == "__main__":
    raise SystemExit(main())
