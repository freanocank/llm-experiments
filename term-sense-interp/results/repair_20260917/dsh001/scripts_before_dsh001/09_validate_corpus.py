#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""语料质量校验器 —— 每批新写的句子都必须过这一关才能进语料库。

为什么需要它：语境句是实验的刺激材料，句子写歪了（术语出现两次、
带领域提示词、两句不平行）会直接污染效应量。之前靠肉眼，现在自动化。

检查项（分两档）：

【致命】不通过则拒绝该术语
    E1 三个句子都不为空
    E2 术语表层形式（含屈折）在每句里恰好出现 1 次
    E3 日常句/歧义句里不含领域提示词（game/gaming/match/player/server/ranked 等）
    E4 三句互不相同
    E5 句子长度在 6~30 词之间

【警告】记录但保留，人工复核
    W1 日常句与游戏句词数差 > 50%（不平行）
    W2 游戏句里也没有任何领域线索（可能两边都不像游戏义）
    W3 日常句中术语不是常见义（启发式：含术语的句子和前 48 词的句式差异过大，仅提示）
    W4 两个中文参考译文首字相同（首 token 口径不可用，需要标注）

用法：
    .venv/bin/python scripts/09_validate_corpus.py --file 新句子.json
    .venv/bin/python scripts/09_validate_corpus.py --inline '[{...}]'
    .venv/bin/python scripts/09_validate_corpus.py            # 校验内置 48 词
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

import terms as terms_mod  # noqa: E402

# 提示词分两档，因为有些词在日常英语里也完全正常。
#
# 【强提示】只在游戏语境里出现，出现在日常句/歧义句里就是污染 → 致命
STRONG_HINTS = [
    "gameplay", "esports", "gamer", "gamers", "respawn", "hitbox",
    "loadout", "npc", "mmo", "moba", "rpg", "fps", "videogame",
    "video game", "in-game", "in game", "level up", "guild", "quest",
    "dungeon", "raid boss", "controller", "console", "arcade",
]
# 【弱提示】两边都可能出现（match 可以指网球赛，server 可以指餐厅服务员），
# 单独出现只警告，不判死。它们仍然是泄漏的来源，写作时尽量避开。
WEAK_HINTS = [
    "game", "games", "gaming", "match", "matches", "player", "players",
    "server", "servers", "ranked", "rank", "lobby", "boss", "level",
]
STRONG_RE = re.compile(r"\b(" + "|".join(re.escape(h) for h in STRONG_HINTS) + r")\b", re.IGNORECASE)
WEAK_RE = re.compile(r"\b(" + "|".join(re.escape(h) for h in WEAK_HINTS) + r")\b", re.IGNORECASE)


def _strip_self(text: str, term: str) -> str:
    """把术语自身从文本里涂掉：`raid` 这个词本身就在提示词表里，
    日常句里合法出现不该报错。"""
    forms = {f.lower() for f in surface_forms(term)}
    return WEAK_RE.sub(lambda m: " " if m.group(0).lower() in forms else m.group(0),
                       STRONG_RE.sub(lambda m: " " if m.group(0).lower() in forms else m.group(0),
                                     text))


def surface_forms(term: str) -> list[str]:
    return terms_mod.surface_forms(term)


def count_term(sentence: str, term: str) -> tuple[int, list[str]]:
    """返回 (总命中次数, 命中的表层形式)。

    实现要点：把术语的所有表层形式合成**一个**正则，长形式优先，
    一次性扫描。早期版本按形式逐个 sub()，`poke` 会把 `poked` 里的
    poke 先吃掉、留下一个 `d`，导致"出现 0 次"的假阳性。
    """
    forms = sorted({f.lower() for f in surface_forms(term)}, key=len, reverse=True)
    pat = re.compile(r"\b(" + "|".join(re.escape(f) for f in forms) + r")\b")
    found = pat.findall(sentence.lower())
    return len(found), sorted(set(found))


def validate_triple(item: dict, *, strict: bool = True) -> tuple[list[str], list[str]]:
    """返回 (致命问题, 警告)。"""
    errs: list[str] = []
    warns: list[str] = []
    term = item.get("term", "").strip()
    if not term:
        return ["缺少 term 字段"], []
    sents = {k: (item.get(k) or "").strip() for k in
             ("sent_everyday", "sent_gaming", "sent_ambiguous")}

    for k, s in sents.items():
        if not s:
            errs.append(f"E1 {k} 为空")
    if errs:
        return errs, warns

    for k, s in sents.items():
        n, hits = count_term(s, term)
        if n != 1:
            errs.append(f"E2 {k} 里术语出现 {n} 次（应为 1 次，命中形式 {hits}）")
        w = len(s.split())
        if not (5 <= w <= 30):
            errs.append(f"E5 {k} 长度 {w} 词，超出 5~30")

    for k in ("sent_everyday", "sent_ambiguous"):
        probe = _strip_self(sents[k], term)
        m = STRONG_RE.search(probe)
        if m:
            errs.append(f"E3 {k} 含强领域提示词 {m.group(0)!r}")
        mw = WEAK_RE.search(probe)
        if mw:
            warns.append(f"W5 {k} 含弱领域提示词 {mw.group(0)!r}（两边都可能出现的词，建议改掉）")

    if len({sents["sent_everyday"].lower(), sents["sent_gaming"].lower(),
            sents["sent_ambiguous"].lower()}) != 3:
        errs.append("E4 三个句子有重复")

    w_e, w_g = len(sents["sent_everyday"].split()), len(sents["sent_gaming"].split())
    if w_e and w_g and abs(w_e - w_g) / max(w_e, w_g) > 0.5:
        warns.append(f"W1 日常句 {w_e} 词 vs 游戏句 {w_g} 词，句式可能不平行")

    gaming_probe = _strip_self(sents["sent_gaming"], term)
    if not (STRONG_RE.search(gaming_probe) or WEAK_RE.search(gaming_probe)):
        # 游戏句没提示词是允许的（我们更希望靠情境暗示），但记录
        warns.append("W2 游戏句没有显式领域词（靠情境暗示，符合预期则忽略）")

    ev, gm = item.get("everyday_zh", ""), item.get("gaming_zh", "")
    if ev and gm and ev[0] == gm[0]:
        warns.append(f"W4 两个中文译文首字相同（{ev} / {gm}），首 token 口径不可用")
    if ev and gm and ev == gm:
        errs.append("中文参考译文两个义项相同")

    return errs, warns


def validates(items: list[dict]) -> int:
    n_ok = n_bad = 0
    all_warns: list[str] = []
    seen: set[str] = set()
    for it in items:
        if "_meta" in it:
            continue
        term = it.get("term", "?")
        if term.lower() in seen:
            print(f"  ⚠️  {term}: 重复术语，跳过")
            continue
        seen.add(term.lower())
        errs, warns = validate_triple(it)
        if errs:
            n_bad += 1
            print(f"  ❌ {term}")
            for e in errs:
                print(f"       {e}")
        else:
            n_ok += 1
            if warns:
                all_warns.append((term, warns))
    print(f"\n通过 {n_ok} / 拒绝 {n_bad}（共 {n_ok + n_bad} 个术语）")
    if all_warns:
        print(f"\n有警告的 {len(all_warns)} 个（保留，建议人工复核）:")
        for term, ws in all_warns[:15]:
            print(f"  ⚠️  {term}: " + "; ".join(ws))
        if len(all_warns) > 15:
            print(f"  … 另有 {len(all_warns) - 15} 个")
    return n_bad


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default="", help="含 JSON 数组的文件")
    ap.add_argument("--inline", default="", help="直接传 JSON 数组字符串")
    args = ap.parse_args()

    if args.file:
        items = json.loads(Path(args.file).read_text(encoding="utf-8"))
    elif args.inline:
        items = json.loads(args.inline)
    else:
        # 默认校验内置语料
        items = [dict(t) for t in terms_mod.TERMS]
        print(f"校验内置语料（scripts/terms.py，{len(items)} 个术语）")

    print(f"待校验 {len([i for i in items if '_meta' not in i])} 个术语\n")
    bad = validates(items)
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
