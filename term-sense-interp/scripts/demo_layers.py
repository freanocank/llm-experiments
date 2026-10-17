#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""单条数据全流程演示 —— 用来回答"层在哪、怎么读、输入输出是什么"。

跑法：
    cd ~/Desktop/term-sense-interp
    .venv/bin/python scripts/demo_layers.py                # 默认用 snowball
    .venv/bin/python scripts/demo_layers.py --term farm

它会依次打印：
    1. 模型长什么样（28 个 block，也就是 28 层）
    2. 输入是什么（一个字符串 prompt）
    3. 模型怎么把它切成 token
    4. 候选译文的概率（义项边际怎么来的）
    5. 每一层的读数（logit lens 怎么来的）
    6. 输出的 JSON 长什么样、存在哪
"""

from __future__ import annotations

import argparse
import json
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

import torch  # noqa: E402
from transformer_lens import HookedTransformer  # noqa: E402

from _lens import make_lens  # noqa: E402


def line(title: str) -> None:
    print("\n" + "=" * 72)
    print(title)
    print("=" * 72)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--term", default="snowball")
    ap.add_argument("--model", default="Qwen/Qwen2.5-1.5B")
    ap.add_argument("--device", default="cpu", help="cpu 最省事；mps 更快但偶尔要处理设备问题")
    args = ap.parse_args()

    ds = [json.loads(l) for l in
          (ROOT / "data" / "processed" / "dataset.jsonl").read_text(encoding="utf-8").splitlines()
          if l.strip()]
    by_key = {(d["term"], d["condition"]): d for d in ds}
    rec = by_key[(args.term, "cond2_gaming")]
    neut = json.loads((ROOT / "results" / "baseline" / "qwen2.5-1.5b-v3_neutral.json")
                      .read_text(encoding="utf-8"))[args.term]

    line("① 模型长什么样")
    model = HookedTransformer.from_pretrained(
        args.model, device=args.device, dtype=torch.float32,
        fold_ln=True, center_unembed=False, center_writing_weights=False,
        default_prepend_bos=False,
    )
    model.eval()
    n_layers = model.cfg.n_layers
    print(f"模型            : {args.model}")
    print(f"n_layers (层数) : {n_layers}   ← 就是 28 个 transformer block，编号 0..{n_layers - 1}")
    print(f"d_model (宽度)  : {model.cfg.d_model}   ← 每层残差流是一个 {model.cfg.d_model} 维向量")
    print(f"d_vocab (词表)  : {model.cfg.d_vocab}  ← 最后投影到这个大小的向量上")
    print(f"n_heads (头数)  : {model.cfg.n_heads}   ← 每层 12 个注意力头")
    print("\n每个 block 的名字和它暴露的'接口'（hook 点）:")
    for l in (0, 1, n_layers - 1):
        print(f"  blocks.{l}  →  blocks.{l}.hook_resid_post   "
              f"形状 (batch, 序列长度, {model.cfg.d_model})")

    line("② 输入：一个字符串")
    prompt = rec["prompt"]
    print("prompt（repr 形式，\\n 是换行）:")
    print(repr(prompt))
    print(f"\nprompt 字符数: {len(prompt)}")

    line("③ 模型怎么把它切成 token")
    p_ids = model.to_tokens(prompt)[0]
    strs = model.to_str_tokens(prompt)
    print(f"token 总数: {len(p_ids)}")
    print("最后 10 个 token:")
    for i, (tid, s) in enumerate(zip(p_ids[-10:].tolist(), strs[-10:]), start=len(p_ids) - 10):
        mark = "  ← 答案从这里开始预测" if i == len(p_ids) - 1 else ""
        print(f"  [{i:>4}] id={tid:<7} 文本={s!r}{mark}")

    line("④ 义项边际：两个候选译文的概率")
    tok = model.tokenizer
    print(f"日常义候选: {rec['cand_everyday']!r}")
    print(f"游戏义候选: {rec['cand_gaming']!r}")
    printed = {}
    for role, cand in (("everyday", rec["cand_everyday"]), ("gaming", rec["cand_gaming"])):
        full = prompt + " " + cand
        c_ids = tok(cand, add_special_tokens=False)["input_ids"]
        with torch.no_grad():
            logits = model(full, return_type="logits")
        first_lp = torch.log_softmax(logits[0, len(p_ids) - 1].float(), dim=-1)[c_ids[0]].item()
        printed[role] = first_lp
        print(f"  {role:<9} 首 token 文本={tok.decode([c_ids[0]])!r:<8} "
              f"log-prob={first_lp:+.4f}")
    print(f"\n  原始差（游戏 - 日常） = {printed['gaming'] - printed['everyday']:+.4f}")
    print(f"  裸词基线下 日常={neut['e_first']:+.4f} 游戏={neut['g_first']:+.4f}")
    margin = ((printed["gaming"] - neut["g_first"])
              - (printed["everyday"] - neut["e_first"]))
    print(f"  校正后义项边际 margin = {margin:+.4f}   "
          f"（>0 偏游戏义 / <0 偏日常义）")

    line("⑤ 逐层读数：logit lens")
    lens = make_lens(model)
    e0 = tok(rec["cand_everyday"], add_special_tokens=False)["input_ids"][0]
    g0 = tok(rec["cand_gaming"], add_special_tokens=False)["input_ids"][0]
    want = {f"blocks.{l}.hook_resid_post" for l in range(n_layers)}
    model.reset_hooks()
    with torch.no_grad():
        _, cache = model.run_with_cache(p_ids, names_filter=lambda n: n in want)
    model.reset_hooks()
    print(f"{'层':>4}  {'resid 范数':>12}  {'日常义首字':>10}  {'游戏义首字':>10}  {'差(游戏-日常)':>14}")
    for l in range(n_layers):
        h = cache[f"blocks.{l}.hook_resid_post"][0, -1]
        ll = lens(h)
        d = (ll[g0] - ll[e0]).item()
        print(f"{l:>4}  {h.norm().item():>12.2f}  {ll[e0].item():>10.2f}  "
              f"{ll[g0].item():>10.2f}  {d:>14.2f}")
    print("\n注：第 27 层的差就是模型最终的选择；中间层的差说明'这一刻它更倾向哪个义项'。")

    line("⑥ 输出：JSON，存在 results/baseline/")
    out_file = ROOT / "results" / "baseline" / "qwen2.5-1.5b-v3.jsonl"
    real = [json.loads(l) for l in out_file.read_text(encoding="utf-8").splitlines()
            if l.strip() and json.loads(l)["term"] == args.term
            and json.loads(l)["condition"] == "cond2_gaming"]
    if real:
        r = real[0]
        print(f"文件: {out_file.relative_to(ROOT)}  （每行一个 JSON，共 288 行）")
        print("这一条的字段:")
        for k in ("term", "condition", "margin_first_soft", "prompt_len", "term_pos",
                  "n_tok_everyday", "n_tok_gaming"):
            print(f"  {k:<20} = {r.get(k)}")
        print(f"  {'margin_by_layer':<20} = {r['margin_by_layer']}")
    print("\n汇总数字在 results/baseline/qwen2.5-1.5b-v3_onsetsummary.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
