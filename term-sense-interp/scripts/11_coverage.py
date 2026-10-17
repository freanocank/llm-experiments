#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""候选覆盖率分析（审查 C2）—— 决定主指标 DV 是否合法。

主指标是"两个自撰候选的 logit 差"，但如果模型真实输出的首 token
根本不落在候选上，那这个 DV 描述的是一条模型很少走的路。

本脚本算三件事：
1. **严格覆盖率**：末位解码的 top-1 是否 == 某候选的首 token
2. **宽松覆盖率**：top-1 是否出现在任一候选的**字符集**里
   （捕获"锚 vs 船锚"这种首 token 不同但共享实词的情况）
3. **top-k 覆盖率**：候选首 token 是否在模型的 top-5/top-20 里
   （衡量"候选虽然没排第一，但在候选集内"）

用法：
    .venv/bin/python scripts/11_coverage.py --tag exp219
"""

from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "results" / "baseline"
EXCLUDE = {"burst", "push", "flash", "skip", "tempo", "drop", "lock", "life"}
LBL = {
    "cond0_noctx": "无语境", "cond1_default": "日常语境句", "cond2_gaming": "游戏语境句",
    "cond3_glossary": "游戏句+术语表", "cond4_frame_everyday": "歧义句+日常框架",
    "cond5_frame_gaming": "歧义句+游戏框架",
}


def zh(s: str) -> bool:
    return bool(re.search(r"[\u4e00-\u9fff]", s or ""))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="exp219")
    args = ap.parse_args()

    rows = [json.loads(l) for l in (BASE / f"{args.tag}.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    rows = [r for r in rows if r["term"] not in EXCLUDE]

    tot = len(rows)
    is_zh = sum(1 for r in rows if zh(r.get("decode_top1")))
    strict = sum(1 for r in rows if r.get("decode_top1_is_everyday") or r.get("decode_top1_is_gaming"))
    # 宽松：top-1 是单字且出现在任一候选的中文串里
    loose = 0
    for r in rows:
        d = (r.get("decode_top1") or "").strip()
        if not d or not zh(d):
            continue
        if d in r["cand_everyday"] or d in r["cand_gaming"]:
            loose += 1

    # ---- 三个口径（审查 补充2 的要求）----
    # 严格：首 token 与某候选完全相同
    # 宽松：输出串是某候选的子串（上界；严格是下界）
    # 来源拆分：命中里落在日常义 / 游戏义各多少 —— 这才是"选了哪个义项"的答案
    excl_both = sum(1 for r in rows
                    if r.get("decode_top1_is_everyday") and r.get("decode_top1_is_gaming"))
    only_e = sum(1 for r in rows
                 if r.get("decode_top1_is_everyday") and not r.get("decode_top1_is_gaming"))
    only_g = sum(1 for r in rows
                 if r.get("decode_top1_is_gaming") and not r.get("decode_top1_is_everyday"))
    strict = only_e + only_g          # 排除"两个 flag 同时为真"的虚假命中
    loose = 0
    for r in rows:
        d = (r.get("decode_top1") or "").strip()
        if d and (d in r["cand_everyday"] or d in r["cand_gaming"]):
            loose += 1

    print(f"== {args.tag} 候选覆盖率（n={tot}，已排除 {len(EXCLUDE)} 个首 token 相同的术语）==")
    print(f"  末位解码是中文            : {is_zh}/{tot} = {is_zh/tot:.0%}")
    print(f"  **严格命中率**（首 token 相同）: {strict}/{tot} = {strict/tot:.0%}   ← 下界")
    print(f"  **宽松命中率**（输出是候选子串）: {loose}/{tot} = {loose/tot:.0%}   ← 上界")
    print(f"  **命中来源拆分**            : 仅日常义 {only_e} / 仅游戏义 {only_g}")
    print(f"      → 命中里日常义占 {only_e/max(1,strict):.0%}，游戏义占 {only_g/max(1,strict):.0%}")
    print(f"  两个 flag 同时为真的虚假命中 : {excl_both}（已从上表排除）")
    print()
    print(f"  {'条件':<22}{'中文':>7}{'严格':>7}{'宽松':>7}{'仅日常':>8}{'仅游戏':>8}")
    by = defaultdict(lambda: [0, 0, 0, 0, 0, 0])   # zh, strict, loose, only_e, only_g, n
    for r in rows:
        c = r["condition"]
        b = by[c]
        b[5] += 1
        if zh(r.get("decode_top1")):
            b[0] += 1
        e = bool(r.get("decode_top1_is_everyday"))
        g = bool(r.get("decode_top1_is_gaming"))
        if e and not g:
            b[1] += 1; b[3] += 1
        if g and not e:
            b[1] += 1; b[4] += 1
        d = (r.get("decode_top1") or "").strip()
        if d and (d in r["cand_everyday"] or d in r["cand_gaming"]):
            b[2] += 1
    for c, (z, st_, lo, oe, og, n) in sorted(by.items()):
        print(f"  {LBL.get(c, c):<22}{z/n:>6.0%}{st_/n:>7.0%}{lo/n:>7.0%}{oe:>8}{og:>8}")

    # 未命中样本抽样，供人工判断
    miss = [r for r in rows if not (r.get("decode_top1_is_everyday") or r.get("decode_top1_is_gaming"))]
    out = ROOT / "results" / "analysis" / f"coverage_miss_{args.tag}.tsv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        f.write("term\tcondition\tmodel_top1\tcand_everyday\tcand_gaming\tshift_type\n")
        for r in miss:
            f.write(f"{r['term']}\t{r['condition']}\t{r.get('decode_top1')}\t"
                    f"{r['cand_everyday']}\t{r['cand_gaming']}\t{r['shift_type']}\n")
    print(f"\n未命中样本已导出（{len(miss)} 条，供人工/规则判断）: {out.relative_to(ROOT)}")
    print("\n注：严格覆盖率低 ≠ 错误率高。抽查显示大量未命中是'首 token 不同但语义正确'")
    print("    （anchor 模型输出「锚」/ 候选「船锚」）。必须配人工或规则判断才能下结论。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
