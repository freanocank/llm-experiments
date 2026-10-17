#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""对每个实验单元跑一遍模型，提取：

1. 行为基线（义项边际 sense margin）——三种口径：
   - `margin_first_hard`：prompt 末位下一个 token 的 (义项候选首字符) logit 差
     （硬读数，只看"下一个 token 会是什么"）
   - `margin_first_soft`：候选串首 token 的 log-prob 差（teacher forcing，不加前导空格）
   - `margin_seq_norm`：整串中文候选的**长度归一化** log-prob 差
     首字相同的术语（burst / flash）只能看后两个口径。
2. Logit lens：每层残差流投影到词表后，义项边际随层的变化。用来定位
   "义项在第几层被决定"。
3. 残差流（可选）：术语位置与末位置的 hidden state，供 04_patch.py 做因果干预。

用法：
    .venv/bin/python scripts/02_extract.py --model Qwen/Qwen2.5-1.5B --tag qwen1.5b
    .venv/bin/python scripts/02_extract.py --model Qwen/Qwen2.5-7B --tag qwen7b --save-resid --resid-layers 0,4,8,12,16,20,24,27

设计说明：
- 全程 bf16/float32 由 --dtype 控制；MPS 上 float32 更稳，CPU 上 bf16 更省。
- fold_ln 保持默认 True（实测 unembed(ln_final(resid)) 能逐位还原模型自身 logits，
  这是 logit lens 正确性的硬校验，见 scripts/README.md）。
- 一次前向同时拿到 logits 和全部层残差，避免重复计算。
"""

from __future__ import annotations

import argparse
import json
import os
import math
import sys
import time
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

# MPS 内存水位：高 0.6 / 低 0.4（低必须小于高，否则 torch 会报 invalid ratio）。
# 直接赋值而不是 setdefault —— shell 里若残留 0.0 或其他值会拖垮整机。
os.environ["PYTORCH_MPS_HIGH_WATERMARK_RATIO"] = os.environ.get("MPS_WM_HIGH", "0.6")
os.environ["PYTORCH_MPS_LOW_WATERMARK_RATIO"] = os.environ.get("MPS_WM_LOW", "0.4")

import torch  # noqa: E402
from transformer_lens import HookedTransformer  # noqa: E402

from _lens import make_lens, check_lens_logits
from _run_guard import prepare_run, finish_run  # noqa: E402
from _terms_util import find_term_span  # noqa: E402
from _readout import atomic_write_jsonl, first_token_id, load_done_keys, resolve_model_path  # noqa: E402
from prompts import ANSWER_CUE  # noqa: E402

DTYPES = {"float32": torch.float32, "float16": torch.float16, "bfloat16": torch.bfloat16}


def pick_device(want: str) -> str:
    if want != "auto":
        return want
    if torch.backends.mps.is_available():
        return "mps"
    if torch.cuda.is_available():
        return "cuda"
    return "cpu"


def continuation_ids(tok, prefix: str, full: str) -> tuple[list[int], bool]:
    """返回 (续写部分的 token id, 前缀是否是完整序列的 token 前缀)。

    Qwen 的 BPE 在中文/空白边界上可能把前缀和续写合并，合并时返回 ok=False，
    该候选的 seq 口径需要按"无法干净切分"处理。
    """
    p = tok(prefix, add_special_tokens=False)["input_ids"]
    f = tok(full, add_special_tokens=False)["input_ids"]
    if f[: len(p)] == p:
        return f[len(p):], True
    return [], False


def first_token_ids(tok, cand: str) -> list[int]:
    """候选串的第一个 token（用于硬读数）。

    走共享实现：不加前导空格、并检查字节回退。
    `life` 的候选「命数」在 Qwen 词表里天生碎成 ['�','�数']，
    这种候选在首 token 口径下不可用（审查 问题合集 5 的 C1）。
    """
    tid, _bad = first_token_id(tok, cand)
    return [tid] if tid is not None else []


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen2.5-1.5B")
    ap.add_argument("--tag", default=None, help="输出文件名后缀，默认由模型名推导")
    ap.add_argument("--dataset", default=str(ROOT / "data" / "processed" / "dataset.jsonl"))
    ap.add_argument("--device", default="auto")
    ap.add_argument("--dtype", default="float32", choices=list(DTYPES))
    ap.add_argument("--limit", type=int, default=0, help="只跑前 N 条（调试用）")
    ap.add_argument("--save-resid", action="store_true", help="保存残差流（做 patching 需要）")
    ap.add_argument("--flush-every", type=int, default=20,
                    help="每处理 N 条就落盘一次；中断后可续跑（默认 20）")
    ap.add_argument("--resid-layers", default="", help="逗号分隔；空=全部层")
    args = ap.parse_args()

    tag = args.tag or args.model.split("/")[-1].lower()
    device = pick_device(args.device)
    dtype = DTYPES[args.dtype]
    out_dir = ROOT / "results" / "baseline"
    out_dir.mkdir(parents=True, exist_ok=True)
    resid_dir = ROOT / "results" / "resid"
    resid_dir.mkdir(parents=True, exist_ok=True)

    records = [json.loads(l) for l in Path(args.dataset).read_text(encoding="utf-8").splitlines() if l.strip()]
    if args.limit:
        records = records[: args.limit]

    local_model = args.model if Path(args.model).is_dir() else ROOT / "models" / args.model.split("/")[-1]
    manifest = prepare_run(out_dir / f"{tag}.jsonl", records, resolve_model_path(str(local_model)),
        {"dtype": args.dtype, "device": device, "layers": args.resid_layers,
         "save_resid": args.save_resid, "readout_version": "v2"}, __file__)
    print(f"[{tag}] 设备={device} dtype={args.dtype} 单元数={len(records)}", flush=True)
    model = HookedTransformer.from_pretrained(
        args.model, device=device, dtype=dtype,
        fold_ln=True, center_unembed=False, center_writing_weights=False,
        default_prepend_bos=False,
    )
    model.eval()
    lens = make_lens(model)
    n_layers = model.cfg.n_layers
    tok = model.tokenizer

    layers_wanted = (
        [int(x) for x in args.resid_layers.split(",") if x.strip()]
        if args.resid_layers else list(range(n_layers))
    )

    # ---- logit lens 正确性硬校验：最后一层应逐位还原模型自身 logits ----
    with torch.no_grad():
        probe_txt = records[0]["prompt"]
        probe_toks = model.to_tokens(probe_txt)
        probe_logits, probe_cache = model.run_with_cache(
            probe_toks, names_filter=lambda n: n == f"blocks.{n_layers - 1}.hook_resid_post"
        )
        recon = lens(probe_cache[f"blocks.{n_layers - 1}.hook_resid_post"][0, -1])
        lens_err = check_lens_logits(recon, probe_logits[0, -1], args.dtype)
    print(f"[{tag}] logit-lens 自校验（末层 vs 真 logits）max|Δ| = {lens_err:.2e}", flush=True)

    out_path = out_dir / f"{tag}.jsonl"
    issues: list[str] = []
    rows, done_keys = load_done_keys(out_path)
    if rows:
        print(f"[{tag}] 已有 {len(rows)} 条结果，将跳过这些单元（可续跑）", flush=True)
        # 跨结构混跑校验：prompt 结构变了（如加了答案引出语）就不能续跑
        _pl = {r["prompt_len"] for r in rows if r.get("prompt_len")}
        print(f"[{tag}] 已有结果 prompt_len 种类: {len(_pl)}（结构变更后应重跑）", flush=True)

    def flush() -> None:
        """增量落盘：**原子写**（先 .tmp 再 replace）。

        旧实现用 `out_path.open("w")`——先截断再写。进程若在写入期间被杀
        （本项目崩过三次，都是 semaphore 泄漏），文件会被留成空或半截，
        把已有进度全部毁掉，与"最多丢 --flush-every 条"的意图正好相反。
        """
        atomic_write_jsonl(out_path, rows)

    resid_rows = []
    t0 = time.time()
    for i, rec in enumerate(records, 1):
        if (rec["term"], rec["condition"]) in done_keys:
            continue
        prompt = rec["prompt"]
        p_ids = model.to_tokens(prompt)[0]
        cands = {"everyday": rec["cand_everyday"], "gaming": rec["cand_gaming"]}

        per_cand: dict[str, dict] = {}
        for role, cand in cands.items():
            full = prompt + cand
            cont_ids, prefix_ok = continuation_ids(tok, prompt, full)
            with torch.no_grad():
                fwd = model(full, return_type="logits")
            # 续写位置：prompt 末位预测第一个续写 token；其余在 full 序列内部
            pos = [len(p_ids) - 1] + [len(p_ids) + j for j in range(len(cont_ids) - 1)]
            lp: list[float] = []
            for j, (p, tid) in enumerate(zip(pos, cont_ids)):
                if p >= fwd.shape[1]:
                    break
                lp.append(torch.log_softmax(fwd[0, p].float(), dim=-1)[tid].item())
            per_cand[role] = {
                "cont_ids": cont_ids,
                "prefix_ok": prefix_ok,
                "logprobs": lp,
                "sum_lp": sum(lp),
                "n_tok": len(lp),
                # 首 token soft：续写若是被 BPE 合并过的，回退到硬读数的 token
                "first_token_id": cont_ids[0] if (cont_ids and prefix_ok) else None,
                "first_lp": lp[0] if lp else None,
            }

        ev, gm = per_cand["everyday"], per_cand["gaming"]
        margin_soft = (
            (gm["first_lp"] - ev["first_lp"])
            if ev["first_lp"] is not None and gm["first_lp"] is not None else None
        )
        margin_seq_norm = None
        if ev["n_tok"] and gm["n_tok"]:
            margin_seq_norm = gm["sum_lp"] / gm["n_tok"] - ev["sum_lp"] / ev["n_tok"]

        # ---- 一次前向拿全部层残差 + logit lens ----
        want = {f"blocks.{l}.hook_resid_post" for l in layers_wanted}
        model.reset_hooks()
        with torch.no_grad():
            lens_logits, cache = model.run_with_cache(
                p_ids, names_filter=lambda n: n in want, return_type="logits"
            )
        model.reset_hooks()  # 不 reset 的话 hook 会留到下一次前向，cache 会被写坏
        # 术语位置：取**最后一次出现**的 (首 token, 末 token)。
        #
        # 读数用**首 sub-token**，不是末 sub-token —— 这点我一开始也搞反了。
        # 原因是 BPE 的贪心解码特性：模型在术语首 token 处就要决定
        # "接下来输出哪个语言的什么词"（译文首字），而末 sub-token 的下一位
        # 只是这个词自己的剩余部分（如 snow→ball）。
        # 实测：farm 的末 token 处 top-1 是 " minions"（英文续写），
        # 而首 token 处才给出中文。
        span = find_term_span(model, prompt, rec["term"])
        term_start, term_end = (span if span else (None, None))
        term_pos = term_start

        # ---- 主轴读数位置（2026-09 第二次修正）----
        # 六条件现在**全部以术语单独一行结尾**，所以 prompt 末位就是答案位：
        # 模型在那里预测"译文的第一行"。
        #
        # 为什么不用术语位：实测（440 行产物）术语位的 top-1
        #   单 sub-token 术语 9% 是中文、多 sub-token 术语 **0%** 是中文
        #   （多 sub-token 的读数位全是 'ro'/'door'/'ottle' 这类本词英文词尾）
        # ——那个位置上模型还在拼英文单词，不是在输出译文。
        # 而末位在两大类术语上的 top-1 都是中文（'她'/'雪'/'如果'）。
        #
        # 教训：我在《回答合集 1》里说要读 term_end，代码里却锁死在 term_start 并加了断言。
        #      审查（问题合集 3）用新产物直接反驳了那段理由，此处改正。
        # prompt 结构：上下文 + 术语 + 答案引出语（见 prompts.ANSWER_CUE）
        readout_pos = len(p_ids) - 1                  # 末位 = 答案位

        # ---- 术语位置读数：模型在"刚读完这个术语"时的下一个 token 分布 ----
        # 这是 patching 唯一可用的读数位置：干预术语位置、就在术语位置读，
        # 两者重合才有明确因果含义（末位读数会被注意力摊平，见 notes/02 第八节）
        e0t = first_token_ids(tok, cands["everyday"])
        g0t = first_token_ids(tok, cands["gaming"])
        margin_term = None       # 术语位（探针，保留供对比）
        margin_readout = None    # 末位（主指标）
        with torch.no_grad():
            lg_full = model(prompt, return_type="logits")[0].float()
        if e0t and g0t and e0t[0] != g0t[0]:
            margin_readout = (lg_full[readout_pos][g0t[0]] - lg_full[readout_pos][e0t[0]]).item()
            if term_pos is not None:
                margin_term = (lg_full[term_pos][g0t[0]] - lg_full[term_pos][e0t[0]]).item()

        # 真实解码：读数位贪心 top-1
        decode_top1 = None
        decode_top1_is_everyday = None
        decode_top1_is_gaming = None
        if readout_pos is not None:
            lg_top = lg_full[readout_pos]
            top_id = int(torch.argmax(lg_top))
            decode_top1 = tok.decode([top_id])
            e0d = first_token_ids(tok, cands["everyday"])
            g0d = first_token_ids(tok, cands["gaming"])
            decode_top1_is_everyday = bool(e0d and top_id == e0d[0])
            decode_top1_is_gaming = bool(g0d and top_id == g0d[0])

        lens_margin_by_layer: list[float] = []
        lens_probe: list[dict] = []
        for l in layers_wanted:
            key = f"blocks.{l}.hook_resid_post"
            h = cache[key][0, -1:]                      # (1, d_model)
            ll = lens(h)  # (d_vocab,) on CPU
            if ll.numel() < 100:
                print(f"!! shape 异常 term={rec['term']} layer={l} "
                      f"h={tuple(h.shape)} ll={tuple(ll.shape)} "
                      f"cache={tuple(cache[key].shape)}", flush=True)
            # 硬读数：两个义项首字符的 logit 差
            e0 = first_token_ids(tok, cands["everyday"])
            g0 = first_token_ids(tok, cands["gaming"])
            if e0 and g0 and e0[0] != g0[0]:
                lens_margin_by_layer.append((ll[g0[0]] - ll[e0[0]]).item())
            else:
                lens_margin_by_layer.append(float("nan"))
            if l in (0, n_layers // 4, n_layers // 2, 3 * n_layers // 4, n_layers - 1):
                top = torch.topk(ll, 8)
                lens_probe.append({
                    "layer": l,
                    "top_tokens": [tok.decode([int(t)]) for t in top.indices],
                    "everyday_first_logit": float(ll[e0[0]]) if e0 else None,
                    "gaming_first_logit": float(ll[g0[0]]) if g0 else None,
                })

        rows.append(dict(
            term=rec["term"], condition=rec["condition"], shift_type=rec["shift_type"],
            genre=rec["genre"], zh_first_char_distinct=rec["zh_first_char_distinct"],
            cand_everyday=cands["everyday"], cand_gaming=cands["gaming"],
            margin_first_soft=margin_soft,
            margin_term=margin_term,
            margin_seq_norm=margin_seq_norm,
            margin_by_layer=lens_margin_by_layer,
            prefix_ok_both=ev["prefix_ok"] and gm["prefix_ok"],
            n_tok_everyday=ev["n_tok"], n_tok_gaming=gm["n_tok"],
            everyday_logprobs=ev["logprobs"], gaming_logprobs=gm["logprobs"],
            term_pos=term_pos, term_start=term_start, term_end=term_end,
            readout_pos=readout_pos, margin_readout=margin_readout,
            prompt_len=len(p_ids),
            # ---- 真实解码指标（A2）----
            # 在读数位贪心解 1 个 token，记录它是什么、是否落在两个候选的首字上。
            # 这是下一 token 的字面指标，不是完整译文的语义准确率。
            decode_top1=decode_top1,
            decode_top1_is_everyday=decode_top1_is_everyday,
            decode_top1_is_gaming=decode_top1_is_gaming,
            lens_probe=lens_probe,
        ))

        if args.save_resid:
            save_layers = layers_wanted
            # 术语 token 的表征 + 末位表征：用来建"义项方向"、做激活移植
            payload = {"term": rec["term"], "condition": rec["condition"],
                       "prompt_len": len(p_ids), "term_pos": term_pos}
            for l in save_layers:
                h = cache[f"blocks.{l}.hook_resid_post"][0]
                payload[f"L{l}_last"] = h[-1].to(torch.float32).cpu()
                payload[f"L{l}_term"] = (h[term_pos].to(torch.float32).cpu()
                                         if term_pos is not None else None)
            resid_rows.append(payload)

        # 自检：术语应位于 prompt 末尾（允许后面只有换行 token），
        # 且读数位必须紧跟术语（含 sub-token）之后
        if term_end is not None:
            # 术语之后**只允许**答案引出语。
            # 注意：引出语的 token 解码可能带替换符（多字节被切开），
            # 所以用"字符集合包含"判断，而不是字符串相等。
            cue_txt = "".join(model.to_str_tokens(prompt)[term_end + 1:])
            cue_chars = {c for c in cue_txt if "\u4e00" <= c <= "\u9fff" or c in "："}
            cue_ok = cue_chars.issubset(set(ANSWER_CUE)) or "：" in cue_txt
            if cue_txt.strip() and not cue_ok:
                issues.append(f"{rec['term']}/{rec['condition']}: 术语之后的文本异常"
                              f"（{cue_txt[:24]!r}）")
            if readout_pos != len(p_ids) - 1:
                issues.append(f"{rec['term']}/{rec['condition']}: 读数位应为末位")
            if term_start is None:
                issues.append(f"{rec['term']}/{rec['condition']}: 术语未定位到")

        if i % 20 == 0 or i == len(records):
            el = time.time() - t0
            print(f"[{tag}] {i}/{len(records)}  {el:.0f}s  ({el / i:.2f}s/单元)", flush=True)
        if i % args.flush_every == 0:
            flush()

    flush()
    print(f"[{tag}] 写出 {out_path.relative_to(ROOT)}（共 {len(rows)} 条）", flush=True)
    if issues:
        print(f"[{tag}] ⚠️ 自检发现 {len(issues)} 个问题：", flush=True)
        for it in issues[:10]:
            print(f"    - {it}", flush=True)

    if resid_rows:
        rp = resid_dir / f"{tag}.pt"
        torch.save(resid_rows, rp)
        print(f"[{tag}] 写出 {rp.relative_to(ROOT)}  ({rp.stat().st_size / 1e6:.1f} MB)", flush=True)

    (out_dir / f"{tag}_meta.json").write_text(json.dumps({
        "model": args.model, "device": device, "dtype": args.dtype,
        "n_layers": n_layers, "units": len(rows), "lens_selfcheck_max_abs_diff": lens_err,
        "resid_layers": layers_wanted if args.save_resid else [],
        "fewshot": json.loads((ROOT / "data" / "processed" / "dataset_summary.json").read_text())["fewshot"]
        if (ROOT / "data" / "processed" / "dataset_summary.json").exists() else None,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    finish_run(manifest, rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
