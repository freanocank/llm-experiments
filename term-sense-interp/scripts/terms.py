# -*- coding: utf-8 -*-
"""多义游戏术语词表 + 手写最小对比语境句。

设计约束（写句子时必须遵守，改句子前先读一遍）：
1. 每个术语两句话，**句式尽量平行、长度尽量接近**，唯一的系统性差异是语义域。
2. 术语在句中只出现一次，且处于"需要靠语境消歧"的位置。
3. 日常句必须是真正常见的日常义，不能是"技术义"；游戏句必须是真实玩家会说出来的话。
4. 句子**不要**出现 "in this game" / "游戏里" 这类元话语——那等于直接把答案写进语境，
   会把"读语境"偷换成"读关键词"。只有在明确的对照组里才允许例外（见 controls）。
5. 中文参考译文只用于确定"义项的首 token"，不用于训练模型。所以译文取**最短自然说法**。

字段说明：
    term            英文术语
    everyday_zh     日常义中文参考（最短自然说法）
    gaming_zh       游戏义中文参考
    shift_type      语义漂移类型（来自术语挖掘结果）
    genre           所属游戏品类
    sent_everyday   日常语境句
    sent_gaming     游戏语境句
    sent_ambiguous  **歧义句**：含该术语、同句式，但不含任何领域线索。
                    用途有两个：(a) 作为"无语境"基线；(b) 同一批材料换不同前缀，
                    做成「日常框架 vs 游戏框架」的最小对比——这是实验最核心的对照。
"""

from __future__ import annotations

TERMS: list[dict] = [
    dict(
        term="snowball",
        everyday_zh="雪球", gaming_zh="滚雪球式扩大优势",
        shift_type="metaphor", genre=["MOBA", "FPS"],
        sent_everyday="The children packed a snowball and threw it at the fence.",
        sent_gaming="One early kill let the team snowball the whole match.",
        sent_ambiguous="Nobody expected the snowball to matter that much.",
    ),
    dict(
        term="feed",
        everyday_zh="喂养", gaming_zh="送人头",
        shift_type="metonymy", genre=["MOBA"],
        sent_everyday="She has to feed the chickens before sunrise.",
        sent_gaming="He kept feeding the enemy mid laner the whole match.",
        sent_ambiguous="They kept asking who was responsible for the feed.",
    ),
    dict(
        term="farm",
        everyday_zh="农场", gaming_zh="刷资源",
        shift_type="narrowing", genre=["MOBA", "MMO"],
        sent_everyday="My grandfather runs a small farm in the south.",
        sent_gaming="He farmed minions for twenty minutes before fighting.",
        sent_ambiguous="Everyone agreed the farm was the reason they fell behind.",
    ),
    dict(
        term="carry",
        everyday_zh="携带", gaming_zh="带飞",
        shift_type="broadening", genre=["MOBA"],
        sent_everyday="Let me carry the boxes upstairs for you.",
        sent_gaming="Their mid laner carried the series almost alone.",
        sent_ambiguous="It was clear from the start who would have to carry.",
    ),
    dict(
        term="tank",
        everyday_zh="坦克", gaming_zh="肉盾位",
        shift_type="broadening", genre=["MOBA", "MMO"],
        sent_everyday="The museum keeps an old tank behind the fence.",
        sent_gaming="Their tank walked in first and ate every cooldown.",
        sent_ambiguous="The tank was the first thing they talked about afterwards.",
    ),
    dict(
        term="support",
        everyday_zh="支持", gaming_zh="辅助位",
        shift_type="narrowing", genre=["MOBA", "FPS"],
        sent_everyday="Her family gave her a lot of support during college.",
        sent_gaming="Their support roamed mid and set up two kills.",
        sent_ambiguous="Nobody could explain why the support was missing.",
    ),
    dict(
        term="lane",
        everyday_zh="小路", gaming_zh="分路兵线",
        shift_type="narrowing", genre=["MOBA"],
        sent_everyday="They walked down a narrow lane between two hedges.",
        sent_gaming="She pushed her lane before rotating to help mid.",
        sent_ambiguous="He said the lane would decide everything.",
    ),
    dict(
        term="jungle",
        everyday_zh="丛林", gaming_zh="打野位",
        shift_type="narrowing", genre=["MOBA"],
        sent_everyday="The expedition cut a path through the dense jungle.",
        sent_gaming="Their jungle ganked mid twice in the first five minutes.",
        sent_ambiguous="The jungle was quiet for most of the match.",
    ),
    dict(
        term="kite",
        everyday_zh="风筝", gaming_zh="拉扯走位",
        shift_type="metaphor", genre=["MOBA", "MMO"],
        sent_everyday="The children flew a kite on the beach all afternoon.",
        sent_gaming="The archer kited the boss around the arena for a full minute.",
        sent_ambiguous="Everyone praised how well he could kite.",
    ),
    dict(
        term="poke",
        everyday_zh="戳", gaming_zh="远程消耗",
        shift_type="metaphor", genre=["MOBA", "FPS"],
        sent_everyday="She poked him in the ribs to wake him up.",
        sent_gaming="The mage poked the enemy laner down from max range.",
        sent_ambiguous="They spent the whole minute trying to poke.",
    ),
    dict(
        term="burst",
        everyday_zh="爆裂", gaming_zh="爆发伤害",
        shift_type="metaphor", genre=["MOBA", "MMO"],
        sent_everyday="The pipe burst under the kitchen sink last night.",
        sent_gaming="Their assassin burst the carry down in a single combo.",
        sent_ambiguous="The burst came before anyone could react.",
        # 注意：两个义项的中文首字都是「爆」，首 token logit 不可用，必须整串打分
        zh_first_char_distinct=False,
    ),
    dict(
        term="tilt",
        everyday_zh="倾斜", gaming_zh="心态崩",
        shift_type="metaphor", genre=["MOBA", "TCG"],
        sent_everyday="The old sign tilts a little to the left.",
        sent_gaming="He tilted after the third loss and started flaming.",
        sent_ambiguous="She said the tilt was obvious to everyone.",
    ),
    dict(
        term="throw",
        everyday_zh="投掷", gaming_zh="送掉比赛",
        shift_type="metaphor", genre=["MOBA"],
        sent_everyday="He can throw the ball across the whole field.",
        sent_gaming="They threw a ten thousand gold lead at the baron.",
        sent_ambiguous="The throw happened right before the end.",
    ),
    dict(
        term="push",
        everyday_zh="推", gaming_zh="推进兵线",
        shift_type="narrowing", genre=["MOBA"],
        sent_everyday="Push the table against the wall before you leave.",
        sent_gaming="They pushed the top lane while the enemy grouped mid.",
        sent_ambiguous="The push started earlier than expected.",
    ),
    dict(
        term="backdoor",
        everyday_zh="后门", gaming_zh="偷家",
        shift_type="metaphor", genre=["MOBA", "RTS"],
        sent_everyday="The delivery staff always use the backdoor.",
        sent_gaming="Their top laner backdoored the base while everyone fought.",
        sent_ambiguous="Nobody noticed the backdoor until it was too late.",
    ),
    dict(
        term="camp",
        everyday_zh="露营", gaming_zh="蹲点",
        shift_type="narrowing", genre=["FPS", "MOBA"],
        sent_everyday="We camp near the lake every summer.",
        sent_gaming="He camped the same corner for three rounds in a row.",
        sent_ambiguous="They complained that the camp was unfair.",
    ),
    dict(
        term="spray",
        everyday_zh="喷洒", gaming_zh="扫射",
        shift_type="metaphor", genre=["FPS"],
        sent_everyday="He spray painted the wall in one afternoon.",
        sent_gaming="She sprayed through the smoke and got two kills.",
        sent_ambiguous="The spray was longer than it needed to be.",
    ),
    dict(
        term="clutch",
        everyday_zh="离合器", gaming_zh="残局救主",
        shift_type="metaphor", genre=["FPS", "MOBA"],
        sent_everyday="Press the clutch before you shift gears.",
        sent_gaming="He clutched the one versus three with a pistol.",
        sent_ambiguous="Everyone was still talking about the clutch.",
    ),
    dict(
        term="peek",
        everyday_zh="偷看", gaming_zh="探头对枪",
        shift_type="narrowing", genre=["FPS"],
        sent_everyday="She peeked through the curtains at the street.",
        sent_gaming="He peeked the same angle twice and died the second time.",
        sent_ambiguous="The peek cost them the round.",
    ),
    dict(
        term="rush",
        everyday_zh="匆忙", gaming_zh="快攻",
        shift_type="narrowing", genre=["FPS"],
        sent_everyday="She rushed through breakfast and missed her train.",
        sent_gaming="They rushed the site before the defenders could set up.",
        sent_ambiguous="The rush worked better than anyone expected.",
    ),
    dict(
        term="smoke",
        everyday_zh="吸烟", gaming_zh="烟雾弹",
        shift_type="metonymy", genre=["FPS"],
        sent_everyday="He stepped outside for a smoke during the break.",
        sent_gaming="She smoked off the entrance so the team could cross.",
        sent_ambiguous="The smoke landed exactly where they wanted it.",
    ),
    dict(
        term="flash",
        everyday_zh="闪光灯", gaming_zh="闪光弹",
        shift_type="metonymy", genre=["FPS"],
        sent_everyday="The flash on my phone is too bright for photos.",
        sent_gaming="He flashed over the wall and caught them completely off guard.",
        sent_ambiguous="The flash decided the fight immediately.",
        zh_first_char_distinct=False,  # 闪光灯 / 闪光弹 首字相同
    ),
    dict(
        term="ace",
        everyday_zh="王牌", gaming_zh="一人团灭",
        shift_type="metonymy", genre=["FPS", "TCG"],
        sent_everyday="She played her ace early and won the point.",
        sent_gaming="He aced the entire enemy team with the last bullet.",
        sent_ambiguous="The ace came out of nowhere.",
    ),
    dict(
        term="spawn",
        everyday_zh="产卵", gaming_zh="出生点",
        shift_type="loan_shift", genre=["FPS", "MOBA"],
        sent_everyday="Salmon swim upstream to spawn each autumn.",
        sent_gaming="He spawned at the far corner and had to rotate.",
        sent_ambiguous="The spawn was closer than they remembered.",
    ),
    dict(
        term="recoil",
        everyday_zh="退缩", gaming_zh="后坐力",
        shift_type="narrowing", genre=["FPS"],
        sent_everyday="She felt him recoil at the news.",
        sent_gaming="The recoil pulled his aim off the target.",
        sent_ambiguous="The recoil made it hard to stay on target.",
    ),
    dict(
        term="lag",
        everyday_zh="滞后", gaming_zh="延迟",
        shift_type="narrowing", genre=["FPS", "MMO"],
        sent_everyday="There is always a lag between policy and results.",
        sent_gaming="The lag spiked and he walked straight into the wall.",
        sent_ambiguous="Everyone blamed the lag for the loss.",
    ),
    dict(
        term="aggro",
        everyday_zh="好斗的", gaming_zh="仇恨值",
        shift_type="loan_shift", genre=["MMO"],
        sent_everyday="The aggro crowd outside the club scared her.",
        sent_gaming="The healer pulled aggro and the whole raid wiped.",
        sent_ambiguous="They argued about who had the aggro.",
    ),
    dict(
        term="loot",
        everyday_zh="掠夺", gaming_zh="战利品",
        shift_type="metonymy", genre=["MMO"],
        sent_everyday="Soldiers looted the abandoned warehouses.",
        sent_gaming="The boss dropped loot nobody in the group needed.",
        sent_ambiguous="He was the only one who wanted the loot.",
    ),
    dict(
        term="raid",
        everyday_zh="突袭", gaming_zh="团队副本",
        shift_type="narrowing", genre=["MMO"],
        sent_everyday="Police raided the warehouse at dawn.",
        sent_gaming="They cleared the raid in under two hours.",
        sent_ambiguous="The raid took longer than anyone planned.",
    ),
    dict(
        term="trash",
        everyday_zh="垃圾", gaming_zh="杂兵",
        shift_type="metaphor", genre=["MMO"],
        sent_everyday="Please take the trash out before dinner.",
        sent_gaming="We skipped the trash and went straight to the boss.",
        sent_ambiguous="Nobody wanted to clear the trash again.",
    ),
    dict(
        term="wipe",
        everyday_zh="擦拭", gaming_zh="团灭",
        shift_type="metaphor", genre=["MMO"],
        sent_everyday="Wipe the table with a damp cloth.",
        sent_gaming="The guild wiped on the last phase three nights in a row.",
        sent_ambiguous="They never recovered from the wipe.",
    ),
    dict(
        term="pull",
        everyday_zh="拉", gaming_zh="开怪",
        shift_type="narrowing", genre=["MMO"],
        sent_everyday="Pull the door shut behind you.",
        sent_gaming="The tank pulled the whole room by accident.",
        sent_ambiguous="The pull went wrong immediately.",
    ),
    dict(
        term="grind",
        everyday_zh="磨碎", gaming_zh="肝",
        shift_type="metaphor", genre=["MMO"],
        sent_everyday="The mill grinds wheat into flour every morning.",
        sent_gaming="He ground out the last three levels over the weekend.",
        sent_ambiguous="The grind took most of the weekend.",
    ),
    dict(
        term="banner",
        everyday_zh="横幅", gaming_zh="卡池",
        shift_type="metonymy", genre=["Gacha"],
        sent_everyday="They hung a banner across the entrance.",
        sent_gaming="The new banner has two limited characters on rate up.",
        sent_ambiguous="Everyone saved for the banner and regretted nothing.",
    ),
    dict(
        term="pity",
        everyday_zh="怜悯", gaming_zh="保底",
        shift_type="metaphor", genre=["Gacha"],
        sent_everyday="He felt a sudden pity for the stray dog.",
        sent_gaming="The pity finally triggered on the seventy-fifth pull.",
        sent_ambiguous="The pity saved the account.",
    ),
    dict(
        term="roll",
        everyday_zh="滚动", gaming_zh="抽卡",
        shift_type="narrowing", genre=["Gacha", "TCG"],
        sent_everyday="The ball rolled under the parked car.",
        sent_gaming="She rolled forty times and got nothing but duplicates.",
        sent_ambiguous="Nobody expected the roll to go that badly.",
    ),
    dict(
        term="whale",
        everyday_zh="鲸鱼", gaming_zh="重氪玩家",
        shift_type="metaphor", genre=["Gacha"],
        sent_everyday="A whale surfaced beside the ferry.",
        sent_gaming="The server's top whale spent more than most guilds.",
        sent_ambiguous="The whale carried the whole server economy.",
    ),
    dict(
        term="salty",
        everyday_zh="咸的", gaming_zh="气急败坏",
        shift_type="metaphor", genre=["Gacha", "MOBA"],
        sent_everyday="The soup tasted a little too salty.",
        sent_gaming="He got salty after losing three ranked games in a row.",
        sent_ambiguous="She was still salty about it the next day.",
    ),
    dict(
        term="reroll",
        everyday_zh="重新掷骰", gaming_zh="刷初始",
        shift_type="narrowing", genre=["Gacha"],
        sent_everyday="You may reroll the dice once per turn.",
        sent_gaming="He rerolled for six hours until he got two five-stars.",
        sent_ambiguous="The reroll finally paid off.",
    ),
    dict(
        term="combo",
        everyday_zh="套餐", gaming_zh="连招",
        shift_type="narrowing", genre=["Fighting", "MOBA"],
        sent_everyday="She ordered the combo with extra fries.",
        sent_gaming="He dropped the combo at the last hit and lost the round.",
        sent_ambiguous="The combo looked easy until they tried it.",
    ),
    dict(
        term="frame",
        everyday_zh="框架", gaming_zh="帧数",
        shift_type="narrowing", genre=["Fighting", "FPS"],
        sent_everyday="He hung the photo in a wooden frame.",
        sent_gaming="That move is minus four frames on block.",
        sent_ambiguous="The frame data decided the matchup.",
    ),
    dict(
        term="stun",
        everyday_zh="使震惊", gaming_zh="眩晕",
        shift_type="narrowing", genre=["Fighting", "MOBA"],
        sent_everyday="The verdict stunned the whole courtroom.",
        sent_gaming="The stun locked him down long enough for the team.",
        sent_ambiguous="The stun landed at the perfect moment.",
    ),
    dict(
        term="spam",
        everyday_zh="垃圾邮件", gaming_zh="无脑连发",
        shift_type="narrowing", genre=["Fighting", "FPS"],
        sent_everyday="My inbox is full of spam again.",
        sent_gaming="He spammed the same projectile until she adapted.",
        sent_ambiguous="The spam stopped working after two rounds.",
    ),
    dict(
        term="read",
        everyday_zh="阅读", gaming_zh="预判",
        shift_type="narrowing", genre=["Fighting"],
        sent_everyday="She read the report on the train home.",
        sent_gaming="He read the wake-up kick and punished it.",
        sent_ambiguous="That was a read, not a guess.",
    ),
    dict(
        term="skip",
        everyday_zh="跳过", gaming_zh="跳关",
        shift_type="narrowing", genre=["Speedrun"],
        sent_everyday="You can skip the intro if you already know the basics.",
        sent_gaming="The new skip saves almost four minutes in the run.",
        sent_ambiguous="Nobody had seen the skip before this weekend.",
    ),
    dict(
        term="route",
        everyday_zh="路线", gaming_zh="速通路线",
        shift_type="narrowing", genre=["Speedrun"],
        sent_everyday="The driver took a longer route to avoid traffic.",
        sent_gaming="His route cuts the second half down to eleven minutes.",
        sent_ambiguous="They spent the evening comparing the route.",
    ),
    dict(
        term="mill",
        everyday_zh="碾磨", gaming_zh="磨牌库",
        shift_type="metaphor", genre=["TCG"],
        sent_everyday="The old mill still grinds flour for the village.",
        sent_gaming="The blue deck mills the opponent out by turn six.",
        sent_ambiguous="The mill closed things out slowly.",
    ),
    dict(
        term="token",
        everyday_zh="代币", gaming_zh="衍生物",
        shift_type="metaphor", genre=["TCG"],
        sent_everyday="You need a token to enter the parking lot.",
        sent_gaming="The spell makes two tokens with flying.",
        sent_ambiguous="The tokens did more work than the spells.",
    ),
]

# 对照组示例：检验"模型是否只是被某个关键词说服"，以及 few-shot 示例是否泄漏义项
# 这些术语只有一个常见义项，用来做 few-shot 的示例，保证示例本身不携带义项偏好
FEWSHOT_TERMS = [
    # (英文句, 目标词, 该词的中文) —— 全部无歧义，避免示例本身携带义项偏好
    ("The kettle is boiling on the stove.", "kettle", "水壶"),
    ("She watered the plants before leaving.", "plants", "植物"),
    ("The bus was ten minutes late again.", "bus", "公交车"),
    ("He forgot his umbrella at the office.", "umbrella", "雨伞"),
    ("They painted the kitchen a pale green.", "kitchen", "厨房"),
    ("The library closes at six on weekdays.", "library", "图书馆"),
    ("My laptop needs a new battery.", "battery", "电池"),
    ("We watched the sunset from the roof.", "sunset", "日落"),
]


def _load_extra_batches() -> list[dict]:
    """合并后续批次（terms_b.py …）。新批次就加到这里。"""
    extra: list[dict] = []
    for mod_name, attr in (("terms_b", "TERMS_B"), ("terms_c", "TERMS_C"), ("terms_d", "TERMS_D"), ("terms_e", "TERMS_E")):
        try:
            mod = __import__(mod_name)
            extra.extend(getattr(mod, attr, []))
        except ModuleNotFoundError:
            pass
    return extra


# 合并所有批次，按 term 去重（先出现的优先）
TERMS = TERMS + [t for t in _load_extra_batches() if t["term"] not in {x["term"] for x in TERMS}]

# 为"术语表给解释"条件（cond6）准备释义。
#
# ⚠️ 审查问题合集 6 的 X1：这个模板**把两个候选译法都逐字写进了 prompt**
#    （`游戏术语，一人团灭的意思，与日常的「王牌」不同` 同时含 cand_gaming 与 cand_everyday），
#    所以 cond6 **无法区分"读懂了描述"与"照抄输入"**。
#    它保留下来只为与已跑完的产物对齐；**干净版本见 cond7 / explain_clean_zh**。
for _t in TERMS:
    _t.setdefault(
        "explain_zh",
        f"游戏术语，{_t['gaming_zh']}的意思，与日常的「{_t['everyday_zh']}」不同",
    )

# cond7 用的**干净解释**：来自 scripts/terms_clean.py，手写、且经硬门槛校验
# **不含任何一个候选串**。未覆盖的术语没有 explain_clean_zh，不参与 cond7。
try:
    from terms_clean import CLEAN_EXPLAIN as _CLEAN
except ImportError:  # terms_clean 缺失时不让整个项目挂掉
    _CLEAN = {}
for _t in TERMS:
    if _t["term"] in _CLEAN:
        _t["explain_clean_zh"] = _CLEAN[_t["term"]]

# 统一切实计算 zh_first_char_distinct —— 不再依赖手工标注。
# 早期 burst/flash 是手工标对的，但后续批次漏标（skip/drop 首字相同却没标），
# 导致 EXCLUDE 漏掉它们、样本量在不同脚本里不一致。
for _t in TERMS:
    _e, _g = _t.get("everyday_zh", ""), _t.get("gaming_zh", "")
    _t["zh_first_char_distinct"] = bool(_e and _g and _e[0] != _g[0])


def surface_forms(term: str) -> list[str]:
    """术语在句子里可能的表层形式。

    实现直接复用 `_terms_util.surface_forms` —— 早期这里和那边各有一份，
    逻辑漂移导致 `dove`（dive 的过去式）在一边算命中、另一边不算，
    数据集自检因此误报。**只有一份实现**是硬要求。
    """
    from _terms_util import surface_forms as _impl
    return _impl(term)


def validate() -> list[str]:
    """返回问题列表；空列表表示词表通过检查。"""
    problems: list[str] = []
    seen: set[str] = set()
    for t in TERMS:
        term = t["term"]
        if term in seen:
            problems.append(f"duplicate term: {term}")
        seen.add(term)
        for key in ("everyday_zh", "gaming_zh", "shift_type", "genre",
                    "sent_everyday", "sent_gaming", "sent_ambiguous"):
            if not t.get(key):
                problems.append(f"{term}: missing field {key}")
        ev = t["sent_everyday"].lower()
        gm = t["sent_gaming"].lower()
        am = t["sent_ambiguous"].lower()
        for name, s in (("everyday", ev), ("gaming", gm), ("ambiguous", am)):
            # 允许屈折形式：句子里的 carry/carried、throw/threw、grind/ground 都算命中
            forms = [f for f in (term, term + "s", term + "ed", term + "ing") if f in s]
            forms += [f for f in INFLECTED.get(term, []) if f in s]
            if not forms:
                problems.append(f"{term}: no surface form of {term!r} in sent_{name}")
        if not any(f in ev for f in (term, *INFLECTED.get(term, []))):
            problems.append(f"{term}: everyday sentence should use the base/expected form")
        # 语境句里不允许出现元话语提示词
        for bad in ("in this game", "in games", "gaming context", "游戏里", "语境"):
            if bad in ev or bad in am:
                problems.append(f"{term}: meta-hint {bad!r} in everyday/ambiguous sentence")
        if ev == gm or ev == am or gm == am:
            problems.append(f"{term}: duplicate sentences")
    return problems


# 不规则/特殊屈折形式，供校验使用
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
    # 第二批补充：不规则动词与拼写变化（校验器和术语定位都要用）
    "smite": ["smote", "smitten", "smites"],
    "dive": ["dove", "dived", "dives"],
    "freeze": ["froze", "frozen", "freezes"],
    "grief": ["griefed", "griefs", "grieving", "grieved", "grieves"],  # f→v 拼写变化
    "creep": ["crept", "creeps", "creeping"],
    "hold": ["held", "holds", "holding"],
    "bank": ["banked", "banks", "banking"],
    "ward": ["warded", "wards", "warding"],
    "ramp": ["ramped", "ramps", "ramping"],
    "stack": ["stacked", "stacks", "stacking"],
    "reset": ["reset", "resets", "resetting"],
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
    "hold": ["held", "holds", "holding"],
    "clean": ["cleaned", "cleans", "cleaning"],
    "cover": ["covered", "covers", "covering"],
    "plant": ["planted", "plants", "planting"],
    "rotate": ["rotated", "rotates", "rotating"],
    "tutor": ["tutors", "tutored", "tutoring"],
}


if __name__ == "__main__":
    issues = validate()
    if issues:
        print(f"FAILED ({len(issues)} issues)")
        for i in issues:
            print("  -", i)
    else:
        print(f"OK: {len(TERMS)} terms, {len(FEWSHOT_TERMS)} few-shot examples")
        from collections import Counter
        print("shift_type:", dict(Counter(t["shift_type"] for t in TERMS)))
