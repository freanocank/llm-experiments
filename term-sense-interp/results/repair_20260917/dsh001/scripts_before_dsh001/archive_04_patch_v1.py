#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Activation patching：把「游戏句」的激活移植进「日常句」，看义项边际能否被翻转。

设计（对应 notes/01 里的步骤 4）：

源 prompt = cond2_gaming（游戏语境句），目标 prompt = cond1_default（日常语境句）。
两者同术语、同模板、同 few-shot，只差一个语境句 —— 干净的最小对比。

三种移植位置，各自回答一个不同的问题：
    term   只移植「术语所在 token」的残差流
           → 义项信息是不是已经写在术语位置的表征里了？
    last   只移植「末位（紧邻译文）token」的残差流
           → 语境信息是什么时候汇入决策位置的？
    both   两处都移植（上界：完全把游戏句的"读法"搬过来）

另外跑两个对照，防止把"随便动一下激活"当成效应：
    random_norm   移植一个同范数的随机向量（噪声基线）
    donor_other   移植**另一个术语**的游戏句激活（语义错配基线）
如果真·移植的效应和这两个对照分不开，那结论就不成立。

用法：
    .venv/bin/python scripts/04_patch.py --model Qwen/Qwen2.5-1.5B --tag qwen2.5-1.5b \
        --layers 0,4,8,12,16,20,24,27
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

import torch  # noqa: E402
from transformer_lens import HookedTransformer  # noqa: E402

from _lens import make_lens  # noqa: E402
from _terms_util import find_term_index  # noqa: E402


def sense_margin_hard(lens, resid: torch.Tensor, e_id: int, g_id: int) -> float:
    """末位残差经 lens 投影后的 (游戏义首字 logit - 日常义首字 logit)。"""
    ll = lens(resid)
    return (ll[g_id] - ll[e_id]).item()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen2.5-1.5B")
    ap.add_argument("--tag", default="qwen2.5-1.5b")
    ap.add_argument("--dataset", default=str(ROOT / "data" / "processed" / "dataset.jsonl"))
    ap.add_argument("--device", default="mps")
    ap.add_argument("--dtype", default="float32", choices=["float32", "bfloat16"])
    ap.add_argument("--layers", default="", help="要移植的层，逗号分隔；空=每 4 层抽一层")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    dtype = {"float32": torch.float32, "bfloat16": torch.bfloat16}[args.dtype]
    records = [json.loads(l) for l in Path(args.dataset).read_text(encoding="utf-8").splitlines() if l.strip()]
    by_key = {(r["term"], r["condition"]): r for r in records}
    terms = sorted({r["term"] for r in records})
    if args.limit:
        terms = terms[: args.limit]

    model = HookedTransformer.from_pretrained(
        args.model, device=args.device, dtype=dtype,
        fold_ln=True, center_unembed=False, center_writing_weights=False,
        default_prepend_bos=False,
    )
    model.eval()
    lens = make_lens(model)
    tok = model.tokenizer
    n_layers = model.cfg.n_layers
    layers = ([int(x) for x in args.layers.split(",") if x.strip()]
              if args.layers else list(range(0, n_layers, 4)) + [n_layers - 1])
    layers = sorted(set(layers))
    print(f"[{args.tag}] patching 层={layers} 术语数={len(terms)}", flush=True)

    def first_id(cand: str) -> int:
        return tok(cand.strip(), add_special_tokens=False)["input_ids"][0]

    def term_pos_of(prompt: str, term: str) -> int | None:
        return find_term_index(model, prompt, term)

    def run_with_patch(prompt: str, layer: int, patch: torch.Tensor, pos: list[int]) -> torch.Tensor:
        """在 layer 的 resid_post 上，把 pos 这些位置替换成 patch，返回末位残差。"""
        captured: dict[str, torch.Tensor] = {}

        def hook(resid, hook):  # noqa: A002
            r = resid.clone()
            for k, p in enumerate(pos):
                r[0, p] = patch[k].to(r.dtype)
            captured["out"] = r
            return r

        with torch.no_grad():
            model.reset_hooks()
            model.add_hook(f"blocks.{layer}.hook_resid_post", hook)
            model(prompt, return_type="logits")
            model.reset_hooks()
        return captured["out"][0, -1]

    rows = []
    t0 = time.time()
    for i, term in enumerate(terms, 1):
        rec_g = by_key[(term, "cond2_gaming")]
        rec_e = by_key[(term, "cond1_default")]
        e_id, g_id = first_id(rec_e["cand_everyday"]), first_id(rec_e["cand_gaming"])
        if e_id == g_id:
            print(f"  跳过 {term}：两义项中文首字相同，硬读数不可用", flush=True)
            continue

        p_g, p_e = rec_g["prompt"], rec_e["prompt"]
        e_len = len(model.to_tokens(p_e)[0])
        pos_g, pos_e = term_pos_of(p_g, term), term_pos_of(p_e, term)
        if pos_g is None or pos_e is None:
            print(f"  跳过 {term}：找不到术语 token 位置", flush=True)
            continue

        # 源激活与基线
        want = {f"blocks.{L}.hook_resid_post" for L in layers}
        model.reset_hooks()
        with torch.no_grad():
            _, cache = model.run_with_cache(
                p_g, names_filter=lambda n: n in want
            )
        model.reset_hooks()
        src = {L: cache[f"blocks.{L}.hook_resid_post"][0].detach().clone() for L in layers}

        model.reset_hooks()
        with torch.no_grad():
            _, cache_e = model.run_with_cache(
                p_e, names_filter=lambda n: n in want
            )
        model.reset_hooks()

        base_margin = sense_margin_hard(lens, cache_e[f"blocks.{layers[-1]}.hook_resid_post"][0, -1], e_id, g_id)
        src_margin = sense_margin_hard(lens, src[layers[-1]][-1], e_id, g_id)

        # 随机对照的向量（同范数）
        gen = torch.Generator().manual_seed(0)

        def rand_like(vec: torch.Tensor) -> torch.Tensor:
            # 在 CPU 上按固定种子生成再搬到目标设备：MPS 的 torch.Generator
            # 不支持 mps 设备类型，传 CPU generator + device='mps' 会直接报错。
            r = torch.randn(vec.shape, generator=gen, dtype=torch.float32).to(vec.device)
            return (r / r.norm() * vec.float().norm()).to(vec.dtype)

        # 语义错配供体：另一个术语的游戏句激活
        donor_term = terms[(terms.index(term) + 1) % len(terms)]
        rec_d = by_key[(donor_term, "cond2_gaming")]
        pos_d = term_pos_of(rec_d["prompt"], donor_term)
        donor: dict[int, torch.Tensor] = {}
        if pos_d is not None:
            model.reset_hooks()
            with torch.no_grad():
                _, cd = model.run_with_cache(rec_d["prompt"], names_filter=lambda n: n in want)
            model.reset_hooks()
            donor = {L: cd[f"blocks.{L}.hook_resid_post"][0].detach().clone() for L in layers}

        for layer in layers:
            for mode in ("term", "last", "both", "random_norm", "donor_other"):
                # 显式构造 (k, d_model) 的 patch，避免 1-D 张量被 patch[0] 静默广播。
                # 上一版就是在这里出的错：patch 是 (d_model,) 时 patch[0] 是个标量，
                # 广播下去把整个位置的激活写成了同一个数，于是所有移植模式读数一模一样。
                if mode == "term":
                    patch = src[layer][pos_g].unsqueeze(0)
                    pos = [pos_e]
                elif mode == "last":
                    patch = src[layer][-1].unsqueeze(0)
                    pos = [e_len - 1]
                elif mode == "both":
                    patch = torch.stack([src[layer][pos_g], src[layer][-1]])
                    pos = [pos_e, e_len - 1]
                elif mode == "random_norm":
                    patch = rand_like(src[layer][pos_g]).unsqueeze(0)
                    pos = [pos_e]
                else:  # donor_other
                    if not donor:
                        continue
                    patch = donor[layer][pos_d].unsqueeze(0)
                    pos = [pos_e]

                assert patch.ndim == 2 and patch.shape[1] == model.cfg.d_model, (
                    f"patch 形状异常: {tuple(patch.shape)}"
                )

                out_last = run_with_patch(p_e, layer, patch, pos)
                m = sense_margin_hard(lens, out_last, e_id, g_id)

                # ---- 硬自校验（只在第一个术语上跑，避免刷屏）----
                if term == terms[0]:
                    checks = {
                        ("term", 0): (src[layer][pos_g].unsqueeze(0), [pos_e]),
                        ("last", n_layers - 1): (src[layer][-1].unsqueeze(0), [e_len - 1]),
                    }
                    expect = None
                    if mode == "both":
                        expect = src_margin
                    if mode == "last" and layer == n_layers - 1:
                        # 把源模型"末位、末层"的残差搬过来，等价于直接用源的那一步输出，
                        # 必须精确等于 src_margin —— 不等就说明移植管线有 bug。
                        if abs(m - src_margin) > 1e-3:
                            print(f"!! 自校验失败: last@L{n_layers-1} 得到 {m:.4f}，"
                                  f"应为 src_margin {src_margin:.4f}", flush=True)
                        else:
                            print(f"[自校验] last@L{n_layers-1} 与 src_margin 一致 "
                                  f"({m:.4f}) ✓", flush=True)

                rows.append(dict(
                    term=term, layer=layer, mode=mode,
                    margin=m, base_margin=base_margin, src_margin=src_margin,
                    shift=m - base_margin,
                ))
            # 层方向自校验：term 模式在最后一层应恰好不动（术语位置的末层残差不参与输出）
            if term == terms[0] and layer == n_layers - 1:
                r_last = [x for x in rows if x["term"] == term and x["layer"] == layer
                          and x["mode"] == "term"]
                if r_last and abs(r_last[-1]["shift"]) > 1e-3:
                    print(f"!! 自校验失败: term@L{layer} 位移应为 0，实际 "
                          f"{r_last[-1]['shift']:.4f}", flush=True)

        if i % 5 == 0 or i == len(terms):
            print(f"[{args.tag}] {i}/{len(terms)}  {time.time() - t0:.0f}s", flush=True)

    out_dir = ROOT / "results" / "patching"
    out_dir.mkdir(parents=True, exist_ok=True)
    outp = out_dir / f"{args.tag}.jsonl"
    with outp.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"[{args.tag}] 写出 {outp.relative_to(ROOT)}  行数={len(rows)}", flush=True)

    # 现场汇总
    import statistics as st
    from collections import defaultdict
    agg: dict[tuple[int, str], list[float]] = defaultdict(list)
    agg_raw: dict[tuple[int, str], list[float]] = defaultdict(list)
    for r in rows:
        agg_raw[(r["layer"], r["mode"])].append(r["shift"])
        sf = r.get("shift_frac")
        if sf is not None and not math.isnan(sf):
            agg[(r["layer"], r["mode"])].append(sf)
    print("\n原始位移（移植后边际的变化，单位 nats；越正 = 越往游戏义推）")
    print(f"{'层':>4} " + "".join(f"{m:>12}" for m in ("term", "last", "both", "random", "donor")))
    for layer in layers:
        cells = []
        for mode in ("term", "last", "both", "random_norm", "donor_other"):
            v = agg_raw.get((layer, mode), [])
            cells.append(f"{st.mean(v):>12.2f}" if v else f"{'-':>12}")
        print(f"{layer:>4} " + "".join(cells))
    print("\n随机/跨术语两个对照必须明显低于 term/both，否则说明效应来自\"随便动一下激活\"")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
