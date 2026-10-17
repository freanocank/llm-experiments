# -*- coding: utf-8 -*-
"""术语定位与形态工具 —— **全项目唯一的实现**。

早期 `terms.py` 和这里各有一份 `surface_forms`，逻辑漂移导致
`dove`（dive 的过去式）在一边算命中、另一边不算，数据集自检因此误报。
现在只保留这一份，`terms.py` 直接转发到这里。
"""

from __future__ import annotations

# 不规则动词与拼写变化：base → 其它表层形式
INFLECTED: dict[str, list[str]] = {
    "carry": ["carried", "carries"],
    "throw": ["threw", "thrown"],
    "grind": ["ground", "grinds"],
    "feed": ["fed", "feeds"],
    "kite": ["kited", "kites"],
    "spray": ["sprayed", "sprays"],
    "peek": ["peeked", "peeks"],
    "loot": ["looted", "loots"],
    "wipe": ["wiped", "wipes"],
    "reroll": ["rerolled", "rerolls"],
    "stun": ["stunned", "stuns"],
    "spam": ["spammed", "spams"],
    "mill": ["mills", "milled"],
    "tilt": ["tilted", "tilts"],
    "flash": ["flashed", "flashes"],
    "smoke": ["smoked", "smokes"],
    "ace": ["aced", "aces"],
    "roll": ["rolled", "rolls"],
    "spawn": ["spawned", "spawns"],
    "skip": ["skipped", "skips"],
    # 第二批补充：不规则动词与拼写变化
    "smite": ["smote", "smitten", "smites", "smiting"],
    "dive": ["dove", "dived", "dives", "diving"],
    "freeze": ["froze", "frozen", "freezes", "freezing"],
    "grief": ["griefed", "griefs", "grieving", "grieved", "grieves"],
    "creep": ["crept", "creeps", "creeping"],
    "hold": ["held", "holds", "holding"],
    "bank": ["banked", "banks", "banking"],
    "ward": ["warded", "wards", "warding"],
    "ramp": ["ramped", "ramps", "ramping"],
    "stack": ["stacked", "stacks", "stacking"],
    "reset": ["resets", "resetting"],
    "lock": ["locked", "locks", "locking"],
    "mark": ["marked", "marks", "marking"],
    "peel": ["peeled", "peels", "peeling"],
    "draft": ["drafted", "drafts", "drafting"],
    "pet": ["pets", "petted", "petting"],
    "mob": ["mobs", "mobbed", "mobbing"],
    "mount": ["mounts", "mounted", "mounting"],
    "trade": ["traded", "trades", "trading"],
    "value": ["values", "valued", "valuing"],
    "close": ["closed", "closes", "closing"],
    "clean": ["cleaned", "cleans", "cleaning"],
    "cover": ["covered", "covers", "covering"],
    "plant": ["planted", "plants", "planting"],
    "rotate": ["rotated", "rotates", "rotating"],
    "tutor": ["tutors", "tutored", "tutoring"],
    "sandbag": ["sandbagged", "sandbagging", "sandbags"],  # 双写 g
    "shred": ["shredded", "shredding", "shreds"],          # 双写 d
    "funnel": ["funnelled", "funneling", "funnels"],
    "swarm": ["swarmed", "swarms", "swarming"],
    "warp": ["warped", "warps", "warping"],
    "enchant": ["enchanted", "enchants", "enchanting"],
    "summon": ["summoned", "summons", "summoning"],
    "choke": ["choked", "chokes", "choking"],
    "spike": ["spiked", "spikes", "spiking"],
    "anchor": ["anchored", "anchors", "anchoring"],
    "boost": ["boosted", "boosts", "boosting"],
    "stream": ["streamed", "streams", "streaming"],
    "dunk": ["dunked", "dunks", "dunking"],
    "brick": ["bricked", "bricks", "bricking"],
}


def surface_forms(term: str) -> list[str]:
    """术语在句子里可能的表层形式，长形式优先。

    英文屈折不是简单加后缀，早期版本直接拼 "ed"/"ing" 生成了
    `pokeed` / `pokeing` 这种不存在的拼写，导致 `poked` 匹配不到。
    规则：
      - 以 e 结尾：+d / 去 e +ing        （poke → poked, poking）
      - 以 y 结尾且前是辅音：变 i +ed    （carry → carried）
      - 短词 CVC：双写尾辅音              （skip → skipped）
      - 其余：+ed / +ing
    再叠加 `INFLECTED` 里的不规则形式。
    """
    t = term.lower()
    forms = {t, t + "s"}
    if t.endswith("e"):
        forms |= {t + "d", t[:-1] + "ing"}
    elif t.endswith("y") and len(t) > 1 and t[-2] not in "aeiou":
        forms |= {t[:-1] + "ied", t + "ing"}
    else:
        forms |= {t + "ed", t + "ing"}
        if (len(t) <= 5 and t[-1] not in "aeiouwxy"
                and t[-2] in "aeiou" and t[-3:-2] not in "aeiou"):
            forms.add(t + t[-1] + "ed")
    forms |= set(INFLECTED.get(t, []))
    return sorted(forms, key=len, reverse=True)


def find_term_span(model, prompt: str, term: str) -> tuple[int, int] | None:
    """返回术语在 prompt 中的 (首 token, 末 token) 位置；找不到返回 None。

    **取最后一次出现**：我们的 prompt 结构是「上下文句 + 术语单独一行」，
    术语在句子里出现一次、在末尾再出现一次。要读的是**末尾那次**
    （模型刚读完术语、准备输出译文的那一刻）。

    历史 bug：早期版本取**第一次**出现，于是在 cond4/cond5（两句都有术语）
    读到了句子中间那个位置，448 条里错了 446 条。

    **返回末 token 而不是首 token**：46% 的术语是多 sub-token 的
    （aggro → ["agg","ro"]），读数必须落在术语**读完**之后，
    否则读的是"半个词"的下一位。

    实现：解码文本匹配（BPE 会把空格并进词首，token id 直接比对不可靠），
    取所有匹配里**最后一个**，并覆盖术语的全部 sub-token。
    """
    strs = [s.strip().lower() for s in model.to_str_tokens(prompt)]
    best: tuple[int, int] | None = None
    for form in surface_forms(term):
        target = form.strip().lower()
        n = len(target)
        for j, first in enumerate(strs):
            if not first or not target.startswith(first):
                continue
            buf = first
            end = j
            for k in range(j + 1, min(j + 8, len(strs))):
                if len(buf) >= n:
                    break
                nxt = strs[k]
                # 不跨行拼接：换行/空白 token 说明这个词已经结束，
                # 否则 "farm" + 下一行 "s" 会被误拼成 "farms"
                if not nxt or not nxt.strip():
                    break
                buf += nxt
                end = k
            if buf[:n] == target:
                best = (j, end) if best is None else max(best, (j, end))
    return best


def find_term_index(model, prompt: str, term: str) -> int | None:
    """兼容旧调用：返回术语**末 token** 位置（读数的正确位置）。"""
    span = find_term_span(model, prompt, term)
    return span[1] if span else None
