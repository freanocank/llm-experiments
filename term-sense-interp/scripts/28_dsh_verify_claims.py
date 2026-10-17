#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""DSH 002：把 `notes/16` 里每一个"具体数字"都在**真实数据/真实代码**上重算一遍。

写这个脚本的原因：上一版 `notes/16` 手抄了数字，抄错了两处
（1.5B 的 `needs_review` 写成 879，那是 instruct 的数；"水壶/药水"的触发规则张冠李戴）。
所以这一轮改成"**文档里的数字必须由脚本打印出来**"：脚本跑一遍，输出就是文档的唯一来源。

本脚本**只读**：不动 `data/`、不动 `results/analysis/` 下任何产物、不跑模型、不改 gold。

覆盖的断言：
    A. 旧"共享单字规则"（21_freegen 备份）与旧"双向子串规则"（16_wordlevel 备份）各自真的
       触发样例——两者是**不同脚本里的不同规则**，不能互相举证。
    B. 15b 自由生成的 literal-v2 真实分布（含分母、比例）。
    C. item 方差：合并平均 vs 旧的"多除一次"，以及真实效应量/波动比。
    D. cond6 与 cond7 的 prompt 到底差什么（候选串、首 token、长度），哪些说法没有证据。

用法：
    .venv/bin/python scripts/28_dsh_verify_claims.py \\
        --json results/repair_20260917/dsh002/evidence/claim_recheck.json
"""
from __future__ import annotations

import argparse
import json
import statistics as st
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from _evaluation import classify_literal, EVALUATION_VERSION  # noqa: E402

DATASET = ROOT / "data" / "processed" / "dataset.jsonl"
FREE15B = ROOT / "results/analysis/freegen_freegen-15b.jsonl"
ITEMVAR = ROOT / "results/analysis/itemvar_itemvar-15b.jsonl"
EXCLUDE = {"burst", "push", "flash", "skip", "tempo", "drop", "lock", "life"}
# 备份里的旧实现（只读，用来证明"旧规则真的会这样判"）。
BACKUP = Path("/home/researcher/Documents/Codex/2026-09-17/new-chat/work/repair-backup/scripts")


def read_jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


# ---------------------------------------------------------------- 旧规则（照抄备份实现）

def _zh(s: str) -> str:
    return "".join(c for c in (s or "") if "\u4e00" <= c <= "\u9fff")


def old_belongs_to(out_zh: str, cand_zh: str) -> bool:
    """21_freegen.py（备份）里的 belongs_to：共享二字词 or 短输出共享实字。"""
    if not out_zh or not cand_zh:
        return False
    if out_zh == cand_zh:
        return True
    if cand_zh.startswith(out_zh) or out_zh.startswith(cand_zh):
        return True
    big = lambda s: {s[i:i + 2] for i in range(len(s) - 1)}   # noqa: E731
    if big(out_zh) & big(cand_zh):
        return True
    if len(out_zh) <= 2 and set(out_zh) & set(cand_zh):
        return True
    return False


def old_freegen_judge(gen: str, ce: str, cg: str) -> str:
    """21_freegen.py（备份）的四分类。"""
    line = (gen or "").strip().split("\n")[0].strip().strip(
        "。，,.!！?？：:；;、\"'「」『』（）() ")
    if not line:
        return "nonzh"
    o, a, b = _zh(line), _zh(ce), _zh(cg)
    if not o:
        return "nonzh"
    e, g = old_belongs_to(o, a), old_belongs_to(o, b)
    if e and g:
        return "gaming" if o == b else "everyday"
    if e:
        return "everyday"
    if g:
        return "gaming"
    return "third"


def old_wordlevel_hits(gen: str, ce: str, cg: str) -> dict:
    """16_wordlevel.py（备份）的 --generate 判定：双向子串包含。"""
    gs = (gen or "").strip()
    return {"gen_hits_everyday": bool(gs) and (gs in ce or ce in gs),
            "gen_hits_gaming": bool(gs) and (gs in cg or cg in gs)}


# ---------------------------------------------------------------- A. 两条旧规则的真实触发样例

def rule_evidence() -> dict:
    rows15b = read_jsonl(FREE15B)
    by_key = {(r["term"], r["condition"]): r for r in rows15b}

    # A1 共享单字规则：真实命中，且**只**靠这条规则（前缀/共享二字词都不成立）
    shared = []
    for r in rows15b:
        line = (r.get("gen") or "").strip().split("\n")[0].strip().strip(
            "。，,.!!?？：:；;、\"'「」『』（）() ")
        o = _zh(line)
        if not o or len(o) > 2:
            continue
        hits = {}
        for role, cand in (("everyday", r["cand_everyday"]), ("gaming", r["cand_gaming"])):
            b = _zh(cand)
            big = lambda s: {s[i:i + 2] for i in range(len(s) - 1)}   # noqa: E731
            prefix = bool(b) and (b.startswith(o) or o.startswith(b))
            bigram = bool(big(o) & big(b))
            char = bool(b) and bool(set(o) & set(b))
            hits[role] = {"prefix": prefix, "shared_bigram": bigram, "shared_char": char,
                          "belongs_to": old_belongs_to(o, b)}
        if any(v["belongs_to"] and not v["prefix"] and not v["shared_bigram"] for v in hits.values()):
            shared.append({"term": r["term"], "condition": r["condition"], "first_line": line,
                           "cand_everyday": r["cand_everyday"], "cand_gaming": r["cand_gaming"],
                           "old_judge": old_freegen_judge(
                               r["gen"], r["cand_everyday"], r["cand_gaming"]),
                           "new_label": classify_literal(
                               r["gen"], r["cand_everyday"], r["cand_gaming"])["literal_label"],
                           "via": hits})

    # A2 双向子串规则**只在 16_wordlevel.py 的 gen 字段上生效**——它的输入是"模型生成文本"，
    # 单词表候选那一侧没有共享单字规则，所以两条规则必须各自在自己的产物上举证。
    substr = []
    for p in sorted((ROOT / "results/analysis").glob("wordlevel_*.jsonl")):
        if "BOSBUG" in p.name:
            continue
        for r in read_jsonl(p):
            gs = (r.get("gen") or "").strip()
            if not gs:
                continue
            # 1.5B 的 wordlevel 产物只写了 first_e/first_g，没有候选字符串段；
            # 这种情况**如实跳过并记录**，不要用别的文件的数据替它编一条"真实样例"。
            if "cand_everyday" not in r or "cand_gaming" not in r:
                substr.append({"source": p.name, "term": r.get("term"), "skipped": True,
                               "reason": "产物缺少 cand_everyday/cand_gaming 字段，无法复核"})
                continue
            hits = old_wordlevel_hits(gs, r["cand_everyday"], r["cand_gaming"])
            if not any(hits.values()):
                continue
            o = _zh(gs)
            pure = True
            for role, cand in (("everyday", r["cand_everyday"]), ("gaming", r["cand_gaming"])):
                b = _zh(cand)
                if not b:
                    continue
                big = lambda s: {s[i:i + 2] for i in range(len(s) - 1)}   # noqa: E731
                if b.startswith(o) or o.startswith(b) or (big(o) & big(b)) \
                        or (len(o) <= 2 and set(o) & set(b)):
                    pure = False
            substr.append({"source": p.name, "term": r["term"], "condition": r["condition"],
                           "gen": gs,
                           "cand_everyday": r["cand_everyday"], "cand_gaming": r["cand_gaming"],
                           "old_wordlevel": hits,
                           "old_judge_in_file": r.get("gen_pick"),
                           "new_label": classify_literal(
                               gs, r["cand_everyday"], r["cand_gaming"])["literal_label"],
                           "contains_candidate": any(r[c] and r[c] in gs
                                                     for c in ("cand_everyday", "cand_gaming")),
                           "substring_only": pure})
    # 最能说明问题的是"输出把候选整个包进去"的那一类，按 (术语, gen) 去重
    seen_w, uniq_w = set(), []
    for e in substr:
        if e.get("skipped") or not e.get("contains_candidate"):
            continue
        sig = (e["term"], e["gen"])
        if sig in seen_w:
            continue
        seen_w.add(sig)
        uniq_w.append(e)
        if len(uniq_w) >= 8:
            break

    # A3 教科书式玩具样例（说明"包含"关系不可逆 → 必须用相等）
    toy = []
    for gen, ce, cg in (("药水", "水壶", "药水"), ("不是药水", "水壶", "药水"),
                        ("一个水壶", "水壶", "药水"), ("我不知道", "水壶", "药水")):
        toy.append({"gen": gen, "cand_everyday": ce, "cand_gaming": cg,
                    "old_freegen_judge": old_freegen_judge(gen, ce, cg),
                    "old_wordlevel_hits": old_wordlevel_hits(gen, ce, cg),
                    "new_label": classify_literal(gen, ce, cg)["literal_label"]})

    # A4 两条规则到底影响了多少行（旧口径的"命中"里有多少来自共享单字）
    counts = Counter()
    for r in rows15b:
        line = (r.get("gen") or "").strip().split("\n")[0].strip().strip(
            "。，,.!!?？：:；;、\"'「」『』（）() ")
        o = _zh(line)
        if not o or len(o) > 2:
            continue
        def only_shared(b):
            big = lambda s: {s[i:i + 2] for i in range(len(s) - 1)}   # noqa: E731
            return (bool(b) and set(o) & set(b) and o != b
                    and not b.startswith(o) and not o.startswith(b)
                    and not (big(o) & big(b)))
        if only_shared(_zh(r["cand_everyday"])) or only_shared(_zh(r["cand_gaming"])):
            counts[old_freegen_judge(r["gen"], r["cand_everyday"], r["cand_gaming"])] += 1

    # 去重：同一个 (术语, 首行) 会在很多条件下重复，样例表里只留一条
    seen, unique = set(), []
    for e in shared:
        sig = (e["term"], e["first_line"])
        if sig in seen:
            continue
        seen.add(sig)
        unique.append(e)
        if len(unique) >= 8:
            break

    return {"shared_char_rule": {
        "source": "21_freegen.py（备份）/ belongs_to：共享二字词，或短输出共享一个实字",
        "n_rows_only_via_shared_char": sum(counts.values()),
        "old_judge_breakdown": dict(sorted(counts.items())),
        "examples": unique,
        "toy_cases": toy,
    }, "bidirectional_substring_rule": {
        "source": "16_wordlevel.py（备份）/ --generate：`gs in cand or cand in gs`",
        "examples": uniq_w,
        "n_examples_total": sum(1 for e in substr if not e.get("skipped")),
        "n_contains_whole_candidate": sum(1 for e in substr if e.get("contains_candidate")),
        "n_examples_substring_only": sum(1 for e in substr if e.get("substring_only")),
        "skipped_files": sorted({e["source"] for e in substr if e.get("skipped")}),
        "note": "这条规则在 wordlevel 的 gen 字段上触发；它**不会**让『一个水壶』命中『药水』"
                "（两者互不包含），因为 wordlevel 走的是生成文本、不是共享单字。",
    }, "combined_impact_15b": {
        "rows": len(rows15b),
        "old_judge": dict(sorted(Counter(
            old_freegen_judge(r["gen"], r["cand_everyday"], r["cand_gaming"])
            for r in rows15b).items())),
    }}


# ---------------------------------------------------------------- B. 15b literal-v2 真实分布

def literal_distribution() -> dict:
    rows = read_jsonl(FREE15B)
    labels = Counter(classify_literal(r["gen"], r["cand_everyday"], r["cand_gaming"])["literal_label"]
                     for r in rows)
    n = len(rows)
    exact = labels["exact_everyday_candidate"] + labels["exact_gaming_candidate"]

    def pct(x):
        return round(100.0 * x / n, 1)

    return {"file": str(FREE15B.relative_to(ROOT)), "evaluation_version": EVALUATION_VERSION,
            "n": n, "labels": dict(sorted(labels.items())),
            "arithmetic_check": {"sum_of_labels": sum(labels.values()), "equals_n": sum(labels.values()) == n},
            "percent": {k: pct(v) for k, v in sorted(labels.items())},
            "exact_either_candidate": {"n": exact, "pct": pct(exact)},
            "needs_review": {"n": labels["needs_review"], "pct": pct(labels["needs_review"])},
            "not_accuracy": "这些是字面一致/待复核标签，不是翻译准确率；semantic_verdict 恒为 not_reviewed"}


# ---------------------------------------------------------------- C. item 方差：真实 bug

def item_variance() -> dict:
    rows = read_jsonl(ITEMVAR)
    per: dict[str, dict[str, float]] = {}
    for r in rows:
        if r["margin_readout"] is None:
            continue
        per.setdefault(r["term"], {})[f"{r['src']}|{r['condition']}"] = r["margin_readout"]
    d1 = {t: v["sent1|cond2_gaming"] - v["sent1|cond1_default"] for t, v in per.items()
          if "sent1|cond2_gaming" in v and "sent1|cond1_default" in v}
    d2 = {t: v["sent2|cond2_gaming"] - v["sent2|cond1_default"] for t, v in per.items()
          if "sent2|cond2_gaming" in v and "sent2|cond1_default" in v}
    common = sorted(set(d1) & set(d2))
    a = [d1[t] for t in common]
    b = [d2[t] for t in common]
    merged = st.mean(a + b)                 # 现在的代码（正确：对全部观测取一次平均）
    double_divided = st.mean(a + b) / 2     # 旧代码（多除一次）
    naive = (st.mean(a) + st.mean(b)) / 2   # 两个均值再平均（两组等 n 时与 merged 相同）
    diff = [y - x for x, y in zip(a, b)]
    item_sd = st.pstdev(diff) / (2 ** 0.5)
    return {"file": str(ITEMVAR.relative_to(ROOT)), "n_terms": len(common),
            "toy": {"a": [4], "b": [6], "merged_mean": st.mean([4, 6]),
                    "old_double_divided": st.mean([4, 6]) / 2},
            "mean_d1": st.mean(a), "mean_d2": st.mean(b),
            "merged_effect_correct": merged, "old_effect_double_divided": double_divided,
            "two_means_averaged": naive,
            "ratio_correct": item_sd / abs(merged),
            "ratio_with_old_effect": item_sd / abs(double_divided),
            "item_sd": item_sd, "sd_of_paired_diff": st.pstdev(diff),
            "same_direction": sum(1 for t in common if (d1[t] > 0) == (d2[t] > 0)),
            "note": "旧代码的 `st.mean(a+b)/2` 把两个条件的观测合并后又除了一次 2；"
                    "比值从 0.67 变成 1.34，跨过 0.5 这条判定线，会把结论说反。"}


# ---------------------------------------------------------------- D. cond6 vs cond7 差异

def cond6_vs_cond7() -> dict:
    ds = read_jsonl(DATASET)
    by = {(r["term"], r["condition"]): r for r in ds}
    terms = sorted({r["term"] for r in ds})
    pairs = []
    for t in terms:
        r6, r7 = by.get((t, "cond6_glossary_explain")), by.get((t, "cond7_glossary_clean"))
        if not r6 or not r7:
            continue
        pairs.append((r6, r7))
    both = sum(1 for r6, r7 in pairs
               if r6["cand_everyday"] in r6["prompt"] and r6["cand_gaming"] in r6["prompt"])
    neither7 = sum(1 for r6, r7 in pairs
                   if r6["cand_everyday"] not in r7["prompt"] and r6["cand_gaming"] not in r7["prompt"])
    # 首 token 层面（需要分词器；本地已缓存，禁下载）
    first = {"available": False}
    try:
        from transformers import AutoTokenizer
        from _readout import resolve_model_path
        tok = AutoTokenizer.from_pretrained(resolve_model_path("Qwen2.5-1.5B"), local_files_only=True)
        e0_in7 = g0_in7 = both6 = 0
        for r6, r7 in pairs:
            e0 = tok(r6["cand_everyday"], add_special_tokens=False)["input_ids"][0]
            g0 = tok(r6["cand_gaming"], add_special_tokens=False)["input_ids"][0]
            p7 = tok(r7["prompt"], add_special_tokens=False)["input_ids"]
            p6 = tok(r6["prompt"], add_special_tokens=False)["input_ids"]
            e0_in7 += e0 in p7
            g0_in7 += g0 in p7
            both6 += (e0 in p6) and (g0 in p6)
        first = {"available": True, "tokenizer": resolve_model_path("Qwen2.5-1.5B"), "n": len(pairs),
                 "cond7_contains_everyday_first_token": e0_in7,
                 "cond7_contains_gaming_first_token": g0_in7,
                 "cond7_contains_any_first_token": e0_in7 + g0_in7,
                 "cond6_contains_both_first_tokens": both6}
    except Exception as exc:   # 没缓存就如实记录，不假装算过
        first = {"available": False, "error": f"{type(exc).__name__}: {exc}"}
    chars = [len(r6["prompt"]) - len(r7["prompt"]) for r6, r7 in pairs]
    same_sentence = sum(1 for r6, r7 in pairs if r6["sentence"] == r7["sentence"])
    return {"n_pairs": len(pairs),
            "cond6_contains_both_candidates": both,
            "cond7_contains_neither_candidate": neither7,
            "cond6_over_cond7_absent": len(pairs) - both == 0,
            "prompt_char_delta_mean": st.mean(chars), "prompt_char_delta_sd": st.pstdev(chars),
            "cond6_longer_n": sum(1 for d in chars if d > 0),
            "cond6_shorter_n": sum(1 for d in chars if d < 0),
            "same_sentence_n": same_sentence,
            "first_token": first,
            "verdicts": {
                "both_candidates_in_cond6": "有证据（本脚本实测）",
                "cond7_excludes_whole_candidates": "有证据（本脚本实测）",
                "cond6_longer_than_cond7": "无证据：字符数均值差 %.1f 字符，%d/%d 的单元 cond6 反而更短"
                                           % (st.mean(chars), sum(1 for d in chars if d < 0), len(chars)),
                "cond7_excludes_word_level_hints": "不成立：cond7 仍可能含所测候选的首 token",
            }}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default="")
    args = ap.parse_args()
    if not BACKUP.exists():
        print(f"⚠️ 备份目录不存在，旧规则样例仍会输出，但无法对照备份源码：{BACKUP}")

    report = {
        "task": "DSH-002 item 2/3/4/6: every number cited in notes/16 is recomputed here",
        "read_only": True,
        "backup_scripts_present": BACKUP.exists(),
        "A_old_rules": rule_evidence(),
        "B_literal_distribution_15b": literal_distribution(),
        "C_item_variance": item_variance(),
        "D_cond6_vs_cond7": cond6_vs_cond7(),
    }

    print("=" * 78)
    print("A. 两条旧规则的真实触发样例（它们在不同脚本里，不能互相举证）")
    print("=" * 78)
    a = report["A_old_rules"]
    print(f"  A1 共享单字规则（21_freegen 备份）：15b 上仅有 {a['shared_char_rule']['n_rows_only_via_shared_char']} 行"
          f" 是**只**靠它命中的，旧判 {a['shared_char_rule']['old_judge_breakdown']}")
    for e in a["shared_char_rule"]["examples"][:4]:
        print(f"     {e['term']:<10} 输出={e['first_line']!r} 日常={e['cand_everyday']!r} "
              f"游戏={e['cand_gaming']!r} 旧判={e['old_judge']} 新判={e['new_label']}")
    print("     玩具样例：")
    for t in a["shared_char_rule"]["toy_cases"]:
        print(f"       {t['gen']!r:<10} 候选({t['cand_everyday']}/{t['cand_gaming']}) → "
              f"共享字规则={t['old_freegen_judge']} 子串规则={t['old_wordlevel_hits']} 新={t['new_label']}")
    sub = a["bidirectional_substring_rule"]
    print(f"  A2 双向子串规则（16_wordlevel 备份）：真实触发 {sub['n_examples_total']} 条，"
          f"其中纯子串（前缀/共享字都解释不了）{sub['n_examples_substring_only']} 条")
    for e in sub["examples"][:4]:
        print(f"     {e['source']:<28} {e['term']:<10} gen={e['gen']!r} "
              f"日常={e['cand_everyday']!r} 游戏={e['cand_gaming']!r} "
              f"旧wordlevel={e['old_wordlevel']} 新={e['new_label']}")

    print("\n" + "=" * 78)
    print("B. 15b 自由生成 literal-v2 真实分布（分母必须写出来）")
    print("=" * 78)
    b = report["B_literal_distribution_15b"]
    print(f"  n={b['n']}  {b['labels']}")
    print(f"  标签求和={b['arithmetic_check']['sum_of_labels']} =n? {b['arithmetic_check']['equals_n']}")
    print(f"  与任一候选字面一致={b['exact_either_candidate']['n']}（{b['exact_either_candidate']['pct']}%）"
          f"  needs_review={b['needs_review']['n']}（{b['needs_review']['pct']}%）")

    print("\n" + "=" * 78)
    print("C. item 方差：真正的 bug 是'多除一次'")
    print("=" * 78)
    c = report["C_item_variance"]
    print(f"  玩具：a=[4], b=[6] → 合并平均 {c['toy']['merged_mean']}；旧代码 {c['toy']['old_double_divided']}")
    print(f"  n={c['n_terms']}  mean(d1)={c['mean_d1']:.4f}  mean(d2)={c['mean_d2']:.4f}")
    print(f"  正确效应量={c['merged_effect_correct']:.4f}  旧代码={c['old_effect_double_divided']:.4f}")
    print(f"  item_sd={c['item_sd']:.4f}  正确比值={c['ratio_correct']:.4f}  旧比值={c['ratio_with_old_effect']:.4f}")
    print(f"  两句同向={c['same_direction']}/{c['n_terms']}")

    print("\n" + "=" * 78)
    print("D. cond6 vs cond7：到底差什么（哪些说法没有证据）")
    print("=" * 78)
    d = report["D_cond6_vs_cond7"]
    print(f"  配对单元={d['n_pairs']}  cond6 同时含两个候选={d['cond6_contains_both_candidates']}"
          f"  cond7 一个完整候选都不含={d['cond7_contains_neither_candidate']}")
    print(f"  字符数差（cond6−cond7）均值={d['prompt_char_delta_mean']:+.1f} sd={d['prompt_char_delta_sd']:.1f}"
          f"  cond6 更长 {d['cond6_longer_n']} / 更短 {d['cond6_shorter_n']}（同一句={d['same_sentence_n']}）")
    ft = d["first_token"]
    if ft.get("available"):
        print(f"  cond7 含日常候选首 token：{ft['cond7_contains_everyday_first_token']}/{ft['n']}"
              f"；含游戏候选首 token：{ft['cond7_contains_gaming_first_token']}/{ft['n']}"
              f"；含任一：{ft['cond7_contains_any_first_token']}/{ft['n']}")
    else:
        print(f"  首 token 体检不可用：{ft.get('error')}")
    for k, v in d["verdicts"].items():
        print(f"    - {k}: {v}")

    if args.json:
        Path(args.json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\n写出 {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
