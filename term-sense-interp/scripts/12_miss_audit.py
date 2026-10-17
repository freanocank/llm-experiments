#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""未命中样本抽检（交接文档的"实验 2"）。

严格命中率 61.8%、宽松 68.9%——**两者之差**是"意思对了但换了措辞"。
剩下的到底是什么，决定 61.8% 这个数健不健康。

把未命中的行自动归入四类（规则化，可复核）：

    ① 换了措辞但意思对   ：输出与候选有包含关系（锚 vs 船锚），或输出是候选的实词子串
    ② 是候选的一部分     ：输出 ⊂ 候选 或 候选 ⊂ 输出（用字/顺序不同）
    ③ **输出了上下文句子的内容**：任务泄漏（模型在翻整句，如 Nobody→没有人）
    ④ 其他               ：需人工看，若高度集中在少数词则该词本身有问题

用法：
    .venv/bin/python scripts/12_miss_audit.py --tag exp224
    .venv/bin/python scripts/12_miss_audit.py --tag exp224 --sample 60
"""

from __future__ import annotations

import argparse
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from terms import TERMS as _TERMS
    # 全语料的术语译法集合：用来识别"模型翻了**别的**术语"
    ALL_GLOSSES = {t["everyday_zh"] for t in _TERMS} | {t["gaming_zh"] for t in _TERMS}
except Exception:  # noqa: BLE001
    ALL_GLOSSES = set()

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "results" / "baseline"
EXCLUDE = {"burst", "push", "flash", "skip", "tempo", "drop", "lock", "life"}

# 中文主语/代词：模型若输出这些，说明它在翻上下文句子而不是术语
SUBJECT_HINTS = {
    "没有人", "他", "他们", "她", "她们", "我", "我们", "你", "你们", "它", "它们",
    "人们", "大家", "每个人", "每个人都", "他的", "她的", "他们的", "医生", "士兵",
    "孩子", "孩子们", "船长", "农民", "猎人", "法师", "骑士", "这", "那", "这个", "那个",
}


def zh_only(s: str) -> str:
    return "".join(ch for ch in (s or "") if "\u4e00" <= ch <= "\u9fff")


def classify(rec: dict) -> tuple[str, str]:
    """返回 (类别, 判定依据)。"""
    out = (rec.get("decode_top1") or "").strip()
    e, g = rec["cand_everyday"], rec["cand_gaming"]
    oe, og = zh_only(out), None

    if not out:
        return "④其他", "输出为空"
    # 英文/拉丁输出 → 模型还在写英文（未进入翻译）
    if not re.search(r"[\u4e00-\u9fff]", out):
        return "③任务泄漏", f"输出非中文（{out[:8]}）"

    # ① / ② 包含关系
    if out in e or out in g:
        return "①换了措辞", f"{out!r} ⊂ 候选"
    if (oe and zh_only(e) and oe in zh_only(e)) or (oe and zh_only(g) and oe in zh_only(g)):
        return "①换了措辞", f"{out!r} 的中文部分 ⊂ 候选"
    if e in out or g in out:
        return "②候选的一部分", f"候选 ⊂ 输出"

    # ③ 主语/代词 → 在翻句子
    if out in SUBJECT_HINTS or (oe and oe in SUBJECT_HINTS):
        return "③任务泄漏", f"输出是句子主语/代词（{out}）"

    # ① 共享实词（一条强的"换了措辞"证据）
    # 例：cover 候选「覆盖」，模型说「遮」——字不同但都是"遮盖"义；
    #     aggro 候选「好斗的」，模型说「狂」——同义。
    # 规则：输出与任一候选**共享至少一个汉字**，且输出是短词（<=3 字）
    if oe and len(oe) <= 3:
        for cand, role in ((e, "日常"), (g, "游戏")):
            shared = set(oe) & set(zh_only(cand))
            if shared:
                return "①换了措辞", f"与{role}义候选共享字 {sorted(shared)}"

    # ④a 翻了**别的**术语（输出正好是语料里另一个词的译法）
    if out in ALL_GLOSSES:
        return "④其他", f"输出是语料中另一术语的译法（{out}）"

    # ④ 其他
    return "④其他", "无规则命中，需人工判"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="exp224")
    ap.add_argument("--sample", type=int, default=0, help="随机抽样条数（0=全量）")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    rows = [json.loads(l) for l in (BASE / f"{args.tag}.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    rows = [r for r in rows if r["term"] not in EXCLUDE]
    miss = [r for r in rows if not (r.get("decode_top1_is_everyday") or r.get("decode_top1_is_gaming"))]

    if args.sample and args.sample < len(miss):
        rnd = random.Random(args.seed)
        miss = rnd.sample(miss, args.sample)

    print(f"== {args.tag} 未命中抽检（n={len(miss)}，总行 {len(rows)}）==\n")
    counts: Counter = Counter()
    by_cond: dict[str, Counter] = defaultdict(Counter)
    examples: dict[str, list[str]] = defaultdict(list)
    for r in miss:
        cat, why = classify(r)
        counts[cat] += 1
        by_cond[r["condition"]][cat] += 1
        if len(examples[cat]) < 8:
            examples[cat].append(f"{r['term']}/{r['condition']}: {r.get('decode_top1')!r} "
                                 f"(日常={r['cand_everyday']} 游戏={r['cand_gaming']}) — {why}")

    total = sum(counts.values())
    print(f"{'类别':<16}{'条数':>6}{'占比':>8}")
    for cat in ("①换了措辞", "②候选的一部分", "③任务泄漏", "④其他"):
        n = counts.get(cat, 0)
        print(f"{cat:<16}{n:>6}{n/max(1,total):>8.1%}")
    print()
    for cat in ("③任务泄漏", "④其他", "①换了措辞"):
        if examples[cat]:
            print(f"--- {cat} 样例")
            for e in examples[cat][:5]:
                print(f"    {e}")
            print()

    print(f"{'条件':<24}" + "".join(f"{c:>10}" for c in ("①换措辞", "②部分", "③泄漏", "④其他")))
    for c in sorted(by_cond):
        cc = by_cond[c]
        n = sum(cc.values())
        print(f"{c:<24}" + "".join(f"{cc.get(k,0)/max(1,n):>9.0%}" for k in
                                   ("①换了措辞", "②候选的一部分", "③任务泄漏", "④其他")))

    # ④ 里是否高度集中在少数术语
    off = [r for r in miss if classify(r)[0] == "④其他"]
    if off:
        top = Counter(r["term"] for r in off).most_common(8)
        print(f"\n④其他 的术语分布 top8: {top}")

    out = ROOT / "results" / "analysis" / f"miss_audit_{args.tag}.tsv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        f.write("term\tcondition\toutput\tcand_everyday\tcand_gaming\tcategory\treason\n")
        for r in miss:
            cat, why = classify(r)
            f.write(f"{r['term']}\t{r['condition']}\t{r.get('decode_top1')}\t"
                    f"{r['cand_everyday']}\t{r['cand_gaming']}\t{cat}\t{why}\n")
    print(f"\n明细写出 {out.relative_to(ROOT)}")
    print("\n判读：")
    print("  ③ 占比 > 10% → 任务泄漏没修干净，要再改 prompt")
    print("  ④ 若高度集中在少数术语 → 那些词本身可能有问题（歧义/候选不当）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
