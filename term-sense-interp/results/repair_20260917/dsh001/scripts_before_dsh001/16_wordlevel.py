#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""整词口径补测（修 P32：主指标只读"答案的第一个 token"）。

## 问题（P32）

主指标 `margin_readout` 读的是**末位 top-1 的那个 token**，而候选命中率
（严格/宽松）也建立在"输出的首 token"上。对**首 token 就是完整词**的英文术语
（`ace` / `anchor` / `carry`）这没问题；但 Qwen2.5 词表把不少游戏词汇切碎了：

    stagger → ['st', 'agger']      chug  → ['ch', 'ug']
    bruiser → ['br', 'uis', 'er']  poise → ['po', 'ise']
    ramp    → ['r', 'amp']         tutor → ['t', 'utor']
    aggro   → ['agg', 'ro']        bait  → ['b', 'ait']

于是模型的输出经常是**目标中文词的第一个字**（「踉」「咕」「斜」「仪」「彪」），
在首 token 口径下**被判成未命中**，但在整词口径下完全可能命中——甚至可能本来
就押在游戏义上。**base 与 instruct 共用同一份词表**（merges.txt / tokenizer.json
md5 完全相同，四尺度也共用），所以这个伪影**污染所有尺度、所有条件、所有版本**。

## 本脚本做什么

对每个 (术语, 条件) 单元，在**同一个 prompt 上**只跑一次前向，然后分别算：

1. **首 token 口径**（现状，作为对照）：末位 top-1 是否命中候选。
2. **整词口径**：把候选串的**完整 token 序列**概率连乘（长度归一化），
   比较 `logP(日常义) / logP(游戏义)`，谁高算谁赢。
3. **贪婪生成口径（可选 `--generate`）**：真解码最多 8 个 token，
   看生成串是否命中候选（最接近"人读到的译文"）。

这样就能回答：**"知道但没调用"的比例在整词口径下会不会变**——
如果会，说明之前那个 56–80% 里有一部分是**测量伪影**。

用法：
    .venv/bin/python scripts/16_wordlevel.py --model models/Qwen2.5-1.5B --tag exp224 --limit 20
    .venv/bin/python scripts/16_wordlevel.py --model models/Qwen2.5-1.5B --tag exp224 --generate
    .venv/bin/python scripts/16_wordlevel.py --model models/Qwen2.5-14B --tag exp224-14b --big

产物：`results/analysis/wordlevel_<tag>.jsonl`（逐单元）+ 终端汇总表。
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from collections import defaultdict
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from _readout import atomic_write_jsonl, load_done_keys, continuation_ids, first_token_id
from _run_guard import prepare_run, finish_run  # noqa: E402
from _terms_util import find_term_span  # noqa: E402

DATASET = ROOT / "data" / "processed" / "dataset.jsonl"
OUTDIR = ROOT / "results" / "analysis"
EXCLUDE = {"burst", "push", "flash", "skip", "tempo", "drop", "lock", "life"}


def resolve_model_path(p: str) -> str:
    """把 `models/Qwen2.5-1.5B` 这种"ModelScope 缓存目录"解析成真正的 snapshot 路径。

    P33：两种下载路径产生了两种目录布局——
      - `00_download_modelscope.py`（早期，走 modelscope SDK）→ `blobs/ + snapshots/<hash>/ + refs/`
      - `00b_fetch_resume.py`（现在）→ 平铺的 `config.json + *.safetensors`
    平铺路径 `Path.exists()` 为真但里面没有 `config.json`，`from_pretrained` 会去猜远端
    然后报"缺 sentencepiece/tiktoken 后端"——**症状和"没下完"一模一样，极易误判**。
    所以统一在这里解析：平铺目录直接用；缓存目录取 snapshots 下唯一一个 hash 目录。
    """
    pth = Path(p)
    if not pth.exists():
        return p
    if (pth / "config.json").exists():
        return str(pth.resolve())
    snaps = sorted((pth / "snapshots").glob("*")) if (pth / "snapshots").is_dir() else []
    for s in snaps:
        if (s / "config.json").exists():
            return str(s.resolve())
    return str(pth.resolve())


def cand_token_ids(tok, s: str) -> list[int]:
    """Keep boundary tokens: invisible does not mean BOS or disposable."""
    return tok(s, add_special_tokens=False)["input_ids"]


def _patch_legacy_cache() -> None:
    """给新版 transformers 补回 `DynamicCache.from_legacy_cache`（P34）。

    InternLM 的 remote code 写于旧版 transformers：
        if use_cache and not isinstance(past_key_values, Cache):
            past_key_values = DynamicCache.from_legacy_cache(past_key_values)
    新版 `transformers`（本机 5.17）**删掉了这个方法**，于是即使 `past_key_values=None`
    也会走到这一行并抛
        AttributeError: type object 'DynamicCache' has no attribute 'from_legacy_cache'

    修法：把旧签名补回去。`past_key_values=None` 时就返回一个空 cache——
    这正是 remote code 想要的语义（"没有历史，从头开始"）。
    纯前向 / 贪婪生成都不需要真缓存，所以这个 shim 足够。
    """
    from transformers.cache_utils import DynamicCache

    if hasattr(DynamicCache, "from_legacy_cache"):
        return

    @classmethod
    def from_legacy_cache(cls, past_key_values=None):
        cache = cls()
        if past_key_values is None:
            return cache
        for layer_idx, layer_past in enumerate(past_key_values):
            if layer_past is None:
                continue
            k, v = layer_past[0], layer_past[1]
            cache.update(k, v, layer_idx)
        return cache

    DynamicCache.from_legacy_cache = from_legacy_cache


def batch_seq_logprob(model, base_ids: list[int], cand_list: list[list[int]]):
    """一次前向给多个候选打分（左侧 padding，只取每个候选自己那一段）。

    返回与 `cand_list` 等长的列表，元素为候选整串的 log 概率之和
    （长度归一化前的原始值）；候选为空则返回 None。

    批量化是必要的：逐候选各跑一次前向，14B 上 1568 单元要 20 分钟以上；
    两个候选拼一个 batch 直接砍半。
    """
    seqs = [base_ids + c for c in cand_list]
    if not all(s for s in seqs):
        return [None] * len(seqs)
    maxlen = max(len(s) for s in seqs)
    pad = model.config.pad_token_id
    if pad is None:
        pad = 0
    ids_t = torch.full((len(seqs), maxlen), pad, dtype=torch.long)
    mask = torch.zeros((len(seqs), maxlen), dtype=torch.long)
    for i, s in enumerate(seqs):
        ids_t[i, maxlen - len(s):] = torch.tensor(s)
        mask[i, maxlen - len(s):] = 1
    dev = next(model.parameters()).device
    with torch.no_grad():
        logits = model(ids_t.to(dev), attention_mask=mask.to(dev)).logits.float().cpu()
    logprobs = torch.log_softmax(logits, dim=-1)
    out = []
    for i, c in enumerate(cand_list):
        if not c:
            out.append(None)
            continue
        # 候选第 j 个 token 的 logP 由它**前一个位置**给出
        start = maxlen - len(c)                      # 候选首 token 的下标
        tot = 0.0
        for j, tid in enumerate(c):
            tot += logprobs[i, start + j - 1, tid].item()
        out.append(tot)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--dataset", default=str(DATASET))
    ap.add_argument("--device", default="mps")
    ap.add_argument("--dtype", default="float32")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--generate", action="store_true", help="额外做贪婪生成（慢）")
    ap.add_argument("--gen-tokens", type=int, default=8)
    ap.add_argument("--big", action="store_true", help="大模型省内存模式（use_cache=False）")
    ap.add_argument("--trust-remote-code", action="store_true",
                    help="InternLM 等自带建模代码的模型必须加（P34）")
    ap.add_argument("--flush-every", type=int, default=25)
    args = ap.parse_args()

    mp = resolve_model_path(args.model)
    trc = args.trust_remote_code
    tok = AutoTokenizer.from_pretrained(mp, local_files_only=True, trust_remote_code=trc)
    dtype = {"float32": torch.float32, "bfloat16": torch.bfloat16,
             "float16": torch.float16}[args.dtype]
    if trc:
        _patch_legacy_cache()

    records = [json.loads(l) for l in Path(args.dataset).read_text(encoding="utf-8").splitlines() if l.strip()]
    if args.limit:
        records = records[: args.limit]

    out_path = OUTDIR / f"wordlevel_{args.tag}.jsonl"
    manifest = prepare_run(out_path, records, mp,
        {"dtype": args.dtype, "device": args.device, "generate": args.generate,
         "gen_tokens": args.gen_tokens, "continuation": "prefix-stable-no-inserted-space-v2"}, __file__)
    model = AutoModelForCausalLM.from_pretrained(
        mp, dtype=dtype, low_cpu_mem_usage=True, local_files_only=True,
        trust_remote_code=trc,
    ).to(args.device).eval()

    rows, done = load_done_keys(out_path)
    print(f"[{args.tag}] 整词口径补测 | {args.model} | 单元={len(records)} | 已有={len(rows)}", flush=True)

    t0 = time.time()

    class W:
        def __init__(self, t):
            self._t = t

        def to_str_tokens(self, prompt: str):
            ids = self._t(prompt, add_special_tokens=False)["input_ids"]
            return [self._t.decode([i]) for i in ids]

    w = W(tok)

    def flush():
        atomic_write_jsonl(out_path, rows)
        print(f"    [flush] {len(rows)} 条 → {out_path.name}", flush=True)

    n_done = 0
    for rec in records:
        key = (rec["term"], rec["condition"])
        if key in done:
            continue
        prompt = rec["prompt"]
        ids = tok(prompt, add_special_tokens=False)["input_ids"]
        span = find_term_span(w, prompt, rec["term"])

        cand_ok = True
        res = {"term": rec["term"], "condition": rec["condition"],
               "shift_type": rec.get("shift_type"), "prompt_len": len(ids),
               "term_end": span[1] if span else None,
               # 候选串必须存：否则事后无法用"生成文本 vs 候选"做整词判读（P32）
               "cand_everyday": rec["cand_everyday"], "cand_gaming": rec["cand_gaming"]}
        cand_ids = {}
        for role in ("cand_everyday", "cand_gaming"):
            c = rec[role]
            cids = continuation_ids(tok, prompt, c)
            cand_ids[role] = cids
            res[f"n_tok_{role.split('_')[1]}"] = len(cids)
            if not cids:
                cand_ok = False
        if cand_ok:
            lp_e, lp_g = batch_seq_logprob(model, ids, [cand_ids["cand_everyday"],
                                                        cand_ids["cand_gaming"]])
            res["word_logp_everyday"] = lp_e
            res["word_logp_gaming"] = lp_g
            res["word_logp_norm_everyday"] = lp_e / len(cand_ids["cand_everyday"])
            res["word_logp_norm_gaming"] = lp_g / len(cand_ids["cand_gaming"])

        # 首 token 口径（只跑一次）
        t = torch.tensor([ids], device=args.device)
        with torch.no_grad():
            logits = model(t).logits[0].float().to("cpu")
        last = logits[len(ids) - 1]
        efirst, _ = first_token_id(tok, rec["cand_everyday"])
        gfirst, _ = first_token_id(tok, rec["cand_gaming"])
        e_id = [efirst] if efirst is not None else []
        g_id = [gfirst] if gfirst is not None else []
        if e_id and g_id:
            res["first_e"] = e_id[0]
            res["first_g"] = g_id[0]
            res["margin_readout_first"] = (last[g_id[0]] - last[e_id[0]]).item()
            res["top1_id"] = int(torch.argmax(last))
            res["top1_str"] = tok.decode([res["top1_id"]])
            res["top1_is_first_e"] = res["top1_id"] == e_id[0]
            res["top1_is_first_g"] = res["top1_id"] == g_id[0]

        # ② 整词口径：长度归一化 log 概率比较
        we, wg = res.get("word_logp_norm_everyday"), res.get("word_logp_norm_gaming")
        if we is not None and wg is not None:
            res["margin_word"] = wg - we
            res["word_pick"] = "gaming" if wg > we else "everyday"
        # ③ 未归一化的整串
        ue, ug = res.get("word_logp_everyday"), res.get("word_logp_gaming")
        if ue is not None and ug is not None:
            res["margin_word_raw"] = ug - ue
            res["word_raw_pick"] = "gaming" if ug > ue else "everyday"

        # ④ 贪婪生成（最接近"人读到的译文"）
        if args.generate:
            t2 = torch.tensor([ids], device=args.device)
            with torch.no_grad():
                gen = model.generate(t2, max_new_tokens=args.gen_tokens, do_sample=False,
                                     pad_token_id=tok.eos_token_id)
            txt = tok.decode(gen[0][len(ids):], skip_special_tokens=True)
            res["gen"] = txt
            gs = txt.strip()
            res["gen_hits_everyday"] = bool(gs) and (gs in rec["cand_everyday"] or rec["cand_everyday"] in gs)
            res["gen_hits_gaming"] = bool(gs) and (gs in rec["cand_gaming"] or rec["cand_gaming"] in gs)
            res["gen_pick"] = ("both" if res["gen_hits_everyday"] and res["gen_hits_gaming"]
                               else "gaming" if res["gen_hits_gaming"]
                               else "everyday" if res["gen_hits_everyday"] else "miss")

        # logit lens 整词口径：各层用 lens 读出候选整串
        lens = rec.get("lens_probe")
        if isinstance(lens, dict):
            res["has_lens"] = True

        rows.append(res)
        n_done += 1
        done.add(key)

        if args.big and n_done % 5 == 0:
            import gc
            gc.collect()
            if args.device == "mps":
                torch.mps.empty_cache()
        if n_done % args.flush_every == 0:
            flush()
            el = time.time() - t0
            print(f"    已 {n_done} 单元，{el:.0f}s，{el/max(1,n_done):.2f}s/单元", flush=True)

    flush()

    finish_run(manifest, rows)

    # ---------------- 汇总 ----------------
    print(f"\n{'='*78}\n整词口径 vs 首 token 口径（{args.tag}）\n{'='*78}")
    by_cond = defaultdict(list)
    for r in rows:
        if r["term"] in EXCLUDE:
            continue
        by_cond[r["condition"]].append(r)
    conds = [c for c in ("cond0_noctx", "cond1_default", "cond2_gaming", "cond3_glossary",
                         "cond4_frame_everyday", "cond5_frame_gaming", "cond6_glossary_explain")
             if c in by_cond]
    print(f"{'条件':<26}{'n':>5}{'首token:偏游戏':>14}{'整词:偏游戏':>13}{'整词未归一:偏游戏':>18}")
    for c in conds:
        v = by_cond[c]
        n = len(v)
        f1 = sum(1 for r in v if r.get("margin_readout_first", 0) > 0) / n
        f2 = sum(1 for r in v if r.get("margin_word", 0) > 0) / n
        f3 = sum(1 for r in v if r.get("margin_word_raw", 0) > 0) / n
        print(f"{c:<26}{n:>5}{f1:>13.1%}{f2:>13.1%}{f3:>17.1%}")

    if args.generate:
        print(f"\n贪婪生成口径（命中率）")
        print(f"{'条件':<26}{'n':>5}{'日常义':>9}{'游戏义':>9}{'未命中':>9}")
        for c in conds:
            v = [r for r in by_cond[c] if "gen" in r]
            if not v:
                continue
            n = len(v)
            e = sum(1 for r in v if r.get("gen_pick") == "everyday")
            g = sum(1 for r in v if r.get("gen_pick") == "gaming")
            print(f"{c:<26}{n:>5}{e/n:>9.1%}{g/n:>9.1%}{1-(e+g)/n:>9.1%}")

    # 多 token 术语的分组对比——伪影最重的那批
    multi = [r for r in rows if r["term"] not in EXCLUDE
             and (r.get("n_tok_everyday", 1) > 1 or r.get("n_tok_gaming", 1) > 1)]
    if multi:
        print(f"\n【关键对照】候选含多 token 的单元（首 token 碎片伪影最重）")
        print(f"  n={len(multi)}")
        a = sum(1 for r in multi if r.get("margin_readout_first", 0) > 0) / len(multi)
        b = sum(1 for r in multi if r.get("margin_word", 0) > 0) / len(multi)
        cc = sum(1 for r in multi if r.get("margin_word_raw", 0) > 0) / len(multi)
        print(f"  偏游戏义占比：首token {a:.1%} → 整词(归一) {b:.1%} → 整词(未归一) {cc:.1%}")
    single = [r for r in rows if r["term"] not in EXCLUDE
              and r.get("n_tok_everyday", 1) == 1 and r.get("n_tok_gaming", 1) == 1]
    if single:
        print(f"\n【对照】候选都是单 token 的单元（伪影最小）")
        print(f"  n={len(single)}")
        a = sum(1 for r in single if r.get("margin_readout_first", 0) > 0) / len(single)
        b = sum(1 for r in single if r.get("margin_word", 0) > 0) / len(single)
        cc = sum(1 for r in single if r.get("margin_word_raw", 0) > 0) / len(single)
        print(f"  偏游戏义占比：首token {a:.1%} → 整词(归一) {b:.1%} → 整词(未归一) {cc:.1%}")

    print(f"\n产物：{out_path}")
    print(f"用时 {time.time()-t0:.0f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
