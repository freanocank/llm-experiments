#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""生成实验数据集（不需要模型，秒级完成）。

产物：
    data/processed/dataset.jsonl      每条 = 一个 (术语, 条件) 实验单元
    data/processed/dataset_summary.json

用法：
    .venv/bin/python scripts/01_build_dataset.py
    .venv/bin/python scripts/01_build_dataset.py --no-fewshot
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

import prompts  # noqa: E402
import terms as terms_mod  # noqa: E402

OUT = ROOT / "data" / "processed"
# cond3 的术语表里允许出现"游戏义"的中文说法，其余条件不允许出现领域提示词
DOMAIN_HINTS = ("game", "gaming", "gameplay", "esports", "gamer")


def sentence_hint_check(rec: dict) -> list[str]:
    """除 cond3 / cond5 外，源句里不应出现任何领域提示词（用词边界匹配）。"""
    if rec["condition"] in ("cond3_glossary", "cond5_frame_gaming"):
        return []
    hits = prompts.meta_hint_hits(rec["sentence"])
    return [f"domain hint {h!r} leaks into {rec['condition']} sentence" for h in hits]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-fewshot", action="store_true", help="去掉 few-shot 示例（消融用）")
    args = ap.parse_args()

    problems = terms_mod.validate()
    if problems:
        print("词表校验失败，先修词表：")
        for p in problems:
            print("  -", p)
        return 1

    records = prompts.build_records(fewshot=not args.no_fewshot)

    # ---- 数据集自检 ----
    issues: list[str] = []
    seen_keys: set[tuple[str, str]] = set()
    for r in records:
        key = (r["term"], r["condition"])
        if key in seen_keys:
            issues.append(f"重复单元 {key}")
        seen_keys.add(key)
        issues += [(f"{r['term']}/{r['condition']}: {p}") for p in sentence_hint_check(r)]
        n = sum(r["prompt"].lower().count(f) for f in terms_mod.surface_forms(r["term"]))
        if n < 1:
            issues.append(f"{r['term']}/{r['condition']}: 术语未出现在 prompt 中")
        if r["cand_everyday"] == r["cand_gaming"]:
            issues.append(f"{r['term']}: 两个义项的参考译文相同")
        if not r["zh_first_char_distinct"]:
            issues.append(f"提示（非错误）{r['term']}: 两义项中文首字相同，首 token 读数不可用，需整串打分")

    # ---- 匹配框架对照的强自检（第一版这两个条件读数完全相同，就是漏了这一步）----
    from prompts import FRAME_EVERYDAY, FRAME_GAMING
    by_key = {(r["term"], r["condition"]): r for r in records}
    for term in sorted({r["term"] for r in records}):
        a = by_key.get((term, "cond4_frame_everyday"))
        b = by_key.get((term, "cond5_frame_gaming"))
        if not a or not b:
            continue
        if a["prompt"] == b["prompt"]:
            issues.append(f"{term}: cond4/cond5 的 prompt 完全相同（框架句没生效）")
        if a["prompt"].replace(FRAME_EVERYDAY, "") != b["prompt"].replace(FRAME_GAMING, ""):
            issues.append(f"{term}: cond4/cond5 除框架句外还有别的差异")
        for r in (a, b):
            # 术语之后只允许答案引出语（ANSWER_CUE）
            from prompts import ANSWER_CUE as _CUE
            tail = r["prompt"][r["prompt"].rfind(term) + len(term):]
            if tail.strip() and tail.strip() != _CUE.strip():
                issues.append(f"{term}/{r['condition']}: 术语之后的文本异常（{tail[:20]!r}）")
            # 用 surface_forms 计数，不能写 prompt.count(term)：
            # 屈折形式（dove / smote / crept）会被漏掉，这里误报过一次。
            _forms = terms_mod.surface_forms(term)
            _pat = re.compile(r"\b(" + "|".join(re.escape(f) for f in _forms) + r")\b")
            if len(_pat.findall(r["prompt"].lower())) < 2:
                issues.append(f"{term}/{r['condition']}: 术语在 prompt 里只出现一次，"
                              f"上下文句里应该也出现一次")

    # ---- 字节回退门槛（审查 B1/B2）----
    # "空格/符号 + 中文" 会让 Qwen 的 BPE 把中文首字切成 UTF-8 字节碎片，
    # 模型会忠实模仿这种碎片模式，污染所有条件。这里自动统计并报警。
    import json as _json
    try:
        from transformers import AutoTokenizer as _AT
        _tok = _AT.from_pretrained("Qwen/Qwen2.5-1.5B", local_files_only=True)
        _bad_total = 0
        _worst = (None, 0)
        for r in records:
            _ids = _tok(r["prompt"], add_special_tokens=False)["input_ids"]
            _b = sum(1 for i in _ids if "\ufffd" in _tok.decode([i]))
            _bad_total += _b
            if _b > _worst[1]:
                _worst = (f"{r['term']}/{r['condition']}", _b)
        summary_bad = {"byte_fallback_total": _bad_total, "worst": list(_worst)}
        if _bad_total:
            print(f"⚠️ 字节回退 token 共 {_bad_total} 个（最差 {_worst}）"
                  f"—— 检查提示词里是否有'空格/符号 + 中文'")
        else:
            print("✅ 字节回退 token: 0（中文切分干净）")
    except Exception as _e:  # noqa: BLE001
        summary_bad = {"error": str(_e)}
        print(f"（跳过字节回退检查: {_e}）")

    # ---- cond7 泄漏硬门槛（审查问题合集 6 的 X1）----
    # cond6 的解释模板把**两个候选串都逐字写进了 prompt**，于是"读懂解释"与
    # "照抄输入"无法区分。cond7 就是为回答这个问题加的，所以**绝不能**让它自己
    # 也带上泄漏——这里用硬失败（不是警告），泄漏不可能悄悄回到数据里。
    _leaks = []
    for r in records:
        if r["condition"] != "cond7_glossary_clean":
            continue
        for _c in (r.get("cand_everyday"), r.get("cand_gaming")):
            if _c and _c in r["prompt"]:
                _leaks.append((r["term"], _c))
    if _leaks:
        print("\n❌ cond7 解释泄漏检测失败——以下 prompt 里出现了候选串：")
        for _t, _c in _leaks[:20]:
            print(f"   {_t}: 含 {_c!r}")
        print(f"   共 {len(_leaks)} 条。修 scripts/terms_clean.py 后重跑。")
        return 1
    _n7 = sum(1 for r in records if r["condition"] == "cond7_glossary_clean")
    if _n7:
        print(f"✅ cond7 泄漏门槛通过：{_n7} 条 prompt 均不含任一候选串")

    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / ("dataset_nofewshot.jsonl" if args.no_fewshot else "dataset.jsonl")
    with path.open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # ---- 数据集版本化（审查 B7）----
    # 每次重建都另存一份带哈希的历史版本，否则旧句子被改动后无法回溯，
    # 基于旧句子的结果与新结果之间的不可比性将无法审计。
    import hashlib as _hl
    import shutil as _sh
    _body = "\n".join(_json.dumps(r, ensure_ascii=False, sort_keys=True) for r in records)
    _hash = _hl.md5(_body.encode("utf-8")).hexdigest()[:12]
    _ver_dir = OUT / "versions"
    _ver_dir.mkdir(exist_ok=True)
    _ver_file = _ver_dir / f"dataset_{len(records)}units_{_hash}.jsonl"
    if not _ver_file.exists():
        _sh.copy(path, _ver_file)
    _versions = sorted(x.name for x in _ver_dir.glob("dataset_*.jsonl"))

    summary = {
        "units": len(records),
        "content_hash": _hash,
        "versions_kept": _versions[-8:],
        "terms": len({r["term"] for r in records}),
        "fewshot": not args.no_fewshot,
        "by_condition": dict(Counter(r["condition"] for r in records)),
        "by_shift_type": dict(Counter(r["shift_type"] for r in records)),
        "first_token_unusable": sorted({r["term"] for r in records
                                        if not r["zh_first_char_distinct"]}),
        "issues": issues,
        "tokenization": summary_bad,
    }
    (OUT / "dataset_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(f"写出 {path.relative_to(ROOT)}  单元数={summary['units']}  术语数={summary['terms']}")
    print("按条件:", summary["by_condition"])
    hard = [i for i in issues if not i.startswith("提示（非错误）")]
    if hard:
        print(f"发现 {len(hard)} 个问题:")
        for i in hard:
            print("  -", i)
        return 1
    print("自检通过。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
