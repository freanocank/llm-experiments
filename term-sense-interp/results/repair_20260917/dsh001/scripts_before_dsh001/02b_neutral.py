#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""给已有结果补一个「中性基线」，用来把义项边际校正成**语境增益**。

为什么需要这一步
----------------
02_extract.py 直接比的是 log P(游戏义候选 | prompt) - log P(日常义候选 | prompt)。
问题是这个差值里混进了**候选词本身在中文里的常用度**：
「滚雪球式扩大优势」天生就比「雪球」罕见，所以即使语境完全一样，差值也会是负的 3~6 个 nats。
实测 1.5B 在"无语境"条件下的均值是 -3.42 —— 这不是模型偏好日常义，而是候选词频率差。

校正方法（PMI 式，每个候选各自减掉自己的中性基线）
--------------------------------------------------
    gain = [log P(游戏候选 | 语境) - log P(游戏候选 | 中性)]
         - [log P(日常候选 | 语境) - log P(日常候选 | 中性)]

基线用「同一模板 + 裸词」的 prompt 测（= cond0 那种形式），
所以两者只差"有没有语境句"，别的都一样。

同时把打分口径改干净：**排除第一个续写 token**。
因为共享首字的术语（"雪球" vs "滚雪球…"）第一个 token 都是「滚/雪」，
它不携带义项信息，但它的 log-prob 噪声很大。排除后，
度量的是"在已经说出口一个字之后，句子会往哪个义项走"——
对共享首字的术语，这才是真正有判别力的部分。

用法：
    .venv/bin/python scripts/02b_neutral.py --tag qwen2.5-1.5b --model Qwen/Qwen2.5-1.5B
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

import torch  # noqa: E402
from transformer_lens import HookedTransformer  # noqa: E402

from prompts import FRAME_EVERYDAY, FRAME_GAMING, build_prompt, build_prompt_with_context  # noqa: E402
from terms import TERMS  # noqa: E402


def cont_ids(tok, prefix: str, full: str) -> tuple[list[int], bool]:
    p = tok(prefix, add_special_tokens=False)["input_ids"]
    f = tok(full, add_special_tokens=False)["input_ids"]
    if f[: len(p)] == p:
        return f[len(p):], True
    return [], False


def seq_logprob(model, prompt: str, cand: str, skip_first: bool) -> tuple[float, float, int]:
    """返回 (总 log-prob, 首 token log-prob, 参与计分的 token 数)。"""
    # 不加前导空格：加了会把中文首字切成 UTF-8 字节碎片
    # （" 王牌" → [' �','�','�','牌']，而 "王牌" → ['王牌']）
    full = prompt + cand
    ids, ok = cont_ids(model.tokenizer, prompt, full)
    if not ok or not ids:
        return float("nan"), float("nan"), 0
    p_len = len(model.to_tokens(prompt)[0])
    with torch.no_grad():
        logits = model(full, return_type="logits")
    lps = []
    for j, tid in enumerate(ids):
        pos = p_len - 1 + j
        if pos >= logits.shape[1]:
            break
        lps.append(torch.log_softmax(logits[0, pos].float(), dim=-1)[tid].item())
    if not lps:
        return float("nan"), float("nan"), 0
    first = lps[0]
    rest = lps[1:] if skip_first else lps
    return (sum(rest) if rest else float("nan")), first, len(rest)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen2.5-1.5B")
    ap.add_argument("--tag", default="qwen2.5-1.5b")
    ap.add_argument("--base-dir", default=str(ROOT / "results" / "baseline"))
    ap.add_argument("--device", default="mps")
    ap.add_argument("--dtype", default="float32", choices=["float32", "bfloat16"])
    args = ap.parse_args()

    dtype = {"float32": torch.float32, "bfloat16": torch.bfloat16}[args.dtype]
    base = Path(args.base_dir)
    src = base / f"{args.tag}.jsonl"
    rows = [json.loads(l) for l in src.read_text(encoding="utf-8").splitlines() if l.strip()]

    model = HookedTransformer.from_pretrained(
        args.model, device=args.device, dtype=dtype,
        fold_ln=True, center_unembed=False, center_writing_weights=False,
        default_prepend_bos=False,
    )
    model.eval()

    # --- 中性基线：同一模板 + 裸词，每个术语只算一次 ---
    # 中性基线：**每个 (术语, 条件) 各自一条**，因为基线必须与上下文用同一个框架。
    # 早期版本每个术语只建一条（无框架），导致 cond4/cond5 的增益被同一个基线减掉、
    # 两个条件的校正字段逐比特相同——"纯框架效应恒为 0"是那个 bug，不是发现。
    neutral_prompts: dict[tuple[str, str], str] = {}
    for t in TERMS:
        for cond in ("cond0_noctx", "cond1_default", "cond2_gaming",
                     "cond3_glossary", "cond4_frame_everyday", "cond5_frame_gaming"):
            frame = None
            if cond == "cond4_frame_everyday":
                frame = FRAME_EVERYDAY
            elif cond == "cond5_frame_gaming":
                frame = FRAME_GAMING
            neutral_prompts[(t["term"], cond)] = build_prompt(
                t["term"], frame=frame, term=t["term"]
            ).rstrip("\n")

    print(f"[{args.tag}] 计算中性基线（{len(neutral_prompts)} 条 = 术语 × 条件）…", flush=True)
    t0 = time.time()
    neut: dict[str, dict[str, float]] = {}
    cand_map = {t["term"]: (t["everyday_zh"], t["gaming_zh"]) for t in TERMS}
    for i, ((term, cond), np_) in enumerate(neutral_prompts.items(), 1):
        e, g = cand_map[term]
        se, fe, ne = seq_logprob(model, np_, e, skip_first=True)
        sg, fg, ng = seq_logprob(model, np_, g, skip_first=True)
        neut[f"{term}|{cond}"] = {
            "e_seq": se, "g_seq": sg, "e_first": fe, "g_first": fg,
            "e_n": ne, "g_n": ng,
        }
        if i % 10 == 0:
            print(f"   {i}/{len(neutral_prompts)}  {time.time() - t0:.0f}s", flush=True)

    # --- 对每条已有结果重新打一遍"排除首 token"的分，并做基线校正 ---
    print(f"[{args.tag}] 重打分 {len(rows)} 条 …", flush=True)
    # 02_extract.py 的产物里没有 source sentence，只有 term/condition。
    # 从 dataset.jsonl 建映射重建同一个 prompt —— 数据集文件没被改过就没问题。
    ds_path = ROOT / "data" / "processed" / "dataset.jsonl"
    ds = [json.loads(l) for l in ds_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    sent_of = {(d["term"], d["condition"]): d["sentence"] for d in ds}
    gloss_of = {(d["term"], d["condition"]): d["cand_gaming"] for d in ds}

    missing = [k for k in sent_of if k[0] not in {r["term"] for r in rows}]
    if missing:
        print(f"[警告] dataset 与结果对不齐：{len(missing)} 个键只在 dataset 里", flush=True)

    for r in rows:
        key = (r["term"], r["condition"])
        if key not in sent_of:
            raise SystemExit(f"结果里有 dataset 中没有的单元: {key}（数据集被重建过？）")
        # 必须按 condition 重建，否则 cond4/cond5 会因为"句子相同、框架不同"被
        # 重建成同一个 prompt —— 这个 bug 让两个条件的读数完全一致，排查花了很久。
        term = r["term"]
        if False:
            pass
        else:
            glossary = (cond2gloss[key] if r["condition"] == "cond3_glossary" else None)
            frame = (FRAME_EVERYDAY if r["condition"] == "cond4_frame_everyday"
                     else FRAME_GAMING if r["condition"] == "cond5_frame_gaming" else None)
            prompt = build_prompt(sent_of[key], glossary=glossary, frame=frame,
                                  term=term).rstrip("\n")
        r["sentence"] = sent_of[key]

    print(f"[{args.tag}] 重打分 {len(rows)} 条 …", flush=True)
    # dataset.jsonl 里只有 term/condition/sentence；prompt 必须按同一模板重建，
    # 而且**每个条件各自重建**（早期这里又用 build_prompt 重建了一次、把 frame 丢了，
    # 导致 cond4/cond5 的校正字段逐比特相同）。
    cond2sentence = {(r["term"], r["condition"]): r["sentence"] for r in rows}
    cond2gloss = {
        (r["term"], r["condition"]): (r["term"], r["cand_gaming"])
        if r["condition"] == "cond3_glossary" else None
        for r in rows
    }

    for r in rows:
        key = (r["term"], r["condition"])
        if key not in sent_of:
            raise SystemExit(f"结果里有 dataset 中没有的单元: {key}（数据集被重建过？）")
        # 必须按 condition 重建，否则 cond4/cond5 会因为"句子相同、框架不同"被
        # 重建成同一个 prompt —— 这个 bug 让两个条件的读数完全一致，排查花了很久。
        term = r["term"]
        if False:
            pass
        else:
            glossary = (cond2gloss[key] if r["condition"] == "cond3_glossary" else None)
            frame = (FRAME_EVERYDAY if r["condition"] == "cond4_frame_everyday"
                     else FRAME_GAMING if r["condition"] == "cond5_frame_gaming" else None)
            prompt = build_prompt(sent_of[key], glossary=glossary, frame=frame,
                                  term=term).rstrip("\n")
        r["sentence"] = sent_of[key]

    print(f"[{args.tag}] 重打分 {len(rows)} 条 …", flush=True)
    # 注意：dataset.jsonl 里只有 term/condition/sentence，prompt 要按同一模板重建，
    # 保证和 02_extract.py 当时用的是同一个字符串。
    cond2sentence = {(r["term"], r["condition"]): r["sentence"] for r in rows}
    cond2gloss = {
        (r["term"], c): (r["term"], r["cand_gaming"]) if c == "cond3_glossary" else None
        for r in rows for c in [r["condition"]]
    }
    for r in rows:
        prompt = build_prompt(
            cond2sentence[(r["term"], r["condition"])],
            glossary=cond2gloss[(r["term"], r["condition"])],
        ).rstrip("\n")
        se, fe, ne = seq_logprob(model, prompt, r["cand_everyday"], skip_first=True)
        sg, fg, ng = seq_logprob(model, prompt, r["cand_gaming"], skip_first=True)
        n = neut[f"{r['term']}|{r['condition']}"]
        r["rest_lp_everyday"], r["rest_lp_gaming"] = se, sg
        r["rest_n_everyday"], r["rest_n_gaming"] = ne, ng
        # 长度归一化后的"语义续写"对数概率（排除首 token）
        r["rest_norm_everyday"] = se / ne if ne else None
        r["rest_norm_gaming"] = sg / ng if ng else None
        r["margin_rest_norm"] = (
            (sg / ng - se / ne) if (ne and ng) else None
        )
        r["prompt"] = prompt
        # 基线校正后的语境增益（核心指标）
        r["gain_everyday"] = se - n["e_seq"] if ne and n["e_n"] else None
        r["gain_gaming"] = sg - n["g_seq"] if ng and n["g_n"] else None
        r["margin_gain"] = (
            r["gain_gaming"] - r["gain_everyday"]
            if r["gain_gaming"] is not None and r["gain_everyday"] is not None else None
        )
        r["margin_first_soft2"] = fg - fe

    out = base / f"{args.tag}_gain.jsonl"
    with out.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    (base / f"{args.tag}_neutral.json").write_text(
        json.dumps(neut, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"[{args.tag}] 写出 {out.relative_to(ROOT)} 与 {args.tag}_neutral.json", flush=True)
    print(f"[{args.tag}] 用时 {time.time() - t0:.0f}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
