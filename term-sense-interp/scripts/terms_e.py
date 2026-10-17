# -*- coding: utf-8 -*-
"""第五批：补足 broadening / loan_shift 到 30 词。"""

from __future__ import annotations

TERMS_E: list[dict] = [
    dict(
        term='leash', everyday_zh='牵引绳', gaming_zh='脱战距离',
        shift_type='broadening', genre=["MOBA", "MMO"],
        sent_everyday='She clipped the leash onto the collar before the walk.',
        sent_gaming='He dragged the wolf past its leash and pulled it to the camp.',
        sent_ambiguous='Nobody could tell how long the leash really was.',
    ),
    dict(
        term='cooldown', everyday_zh='降温', gaming_zh='冷却',
        shift_type='broadening', genre=["MOBA", "RPG"],
        sent_everyday='The runners stretched during their cooldown after the race.',
        sent_gaming='She waited out the cooldown before casting the second spell.',
        sent_ambiguous='Everyone waited for the cooldown to finish before moving on.',
    ),
    dict(
        term='fodder', everyday_zh='饲料', gaming_zh='强化素材',
        shift_type='broadening', genre=["gacha", "RPG"],
        sent_everyday='The farmer stored fodder for the cattle through the winter.',
        sent_gaming='He fed three spare copies as fodder into his best unit.',
        sent_ambiguous='Nobody could guess how much fodder was still needed.',
    ),
    dict(
        term='mulligan', everyday_zh='重打一杆', gaming_zh='起手换牌',
        shift_type='loan_shift', genre=["TCG", "card game"],
        sent_everyday='He asked for a mulligan after slicing the ball into the trees.',
        sent_gaming='She took a mulligan and kept the stronger opening hand.',
        sent_ambiguous='Nobody expected a mulligan at that point in the evening.',
    ),
    dict(
        term='extract', everyday_zh='提取', gaming_zh='撤离',
        shift_type='loan_shift', genre=["extraction shooter", "FPS"],
        sent_everyday='The lab can extract the oil from the seeds in one pass.',
        sent_gaming='They fought to the extract with two crates of salvage on their backs.',
        sent_ambiguous='Nobody was sure how the extract would go that night.',
    ),
]
