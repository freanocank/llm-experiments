# -*- coding: utf-8 -*-
"""第二句语料 —— 回应审查《总体评估与短板修订》第 2 项（"每词只有一句"）。

## 为什么要写这个

原刺激集里每个 `(术语, 条件)` **只有一句**，于是**术语方差与句子方差完全共线**：
无法区分"这一操纵有效"与"这 224 句话恰好有效"。
审查方给的折中方案是：**抽 50 词、每词再写 2 句**，估出 item 方差与效应量的比值。

- 若 **item 方差 ≪ 效应** → 短板降为"可忽略"，正文一句话带过
- 若 **两者量级接近** → 短板升回必修，需要认真补语料

## 结构

`SENT2[term] = {"sent_everyday": ..., "sent_gaming": ...}`

第二句与第一句**保持同样的句式与长度量级**（都是平铺直叙的短陈述句），
唯一变化的是**具体场景**，这样 item 方差测的才是"换一句话"的影响，
而不是"换一种文体"的影响。

## 注意

- 每个新句子里目标词**必须出现一次**，且用的是与第一句相同的词形或同一词族的常见屈折
  （`farm` → `farmed`，`snowball` → `snowballed`），
  `_terms_util.surface_forms()` 已覆盖常见屈折；
- **不写"ambiguous"那句**——本轮的 item 方差只针对 cond1/cond2 这一对
  （语境效应），这是主结论里最强的一条，也最需要知道它稳不稳。
"""

from __future__ import annotations

SENT2: dict[str, dict[str, str]] = {
    # ---------------- broadening ----------------
    "carry": {"sent_everyday": "She used a cart to carry the boxes upstairs.",
              "sent_gaming": "Their jungler carried the game after a rough start."},
    "tank": {"sent_everyday": "The farmer filled the tank with diesel.",
             "sent_gaming": "He tanked the dragon damage while the team killed it."},
    "hero": {"sent_everyday": "The firefighter was treated as a local hero.",
             "sent_gaming": "Her hero died early so she waited to respawn."},
    "champion": {"sent_everyday": "The champion lifted the trophy in front of the crowd.",
                 "sent_gaming": "He picked a champion that fits the team composition."},
    "operator": {"sent_everyday": "The operator answered the call within two rings.",
                 "sent_gaming": "That operator can breach walls with a special gadget."},
    "bruiser": {"sent_everyday": "A bruiser shoved past him at the club entrance.",
                "sent_gaming": "We needed a bruiser to survive the enemy burst."},
    "dealer": {"sent_everyday": "The dealer offered him a better price on the car.",
               "sent_gaming": "Their main dealer died first, so the fight was lost."},
    "healer": {"sent_everyday": "The healer used herbs to treat the wound.",
               "sent_gaming": "Our healer kept the front line alive through the whole fight."},
    "farmer": {"sent_everyday": "The farmer sold his wheat at the market.",
               "sent_gaming": "Their farmer stayed in the jungle and avoided every fight."},
    "ranger": {"sent_everyday": "The ranger warned hikers about the closed trail.",
               "sent_gaming": "The ranger picked off enemies from behind the ridge."},
    "monk": {"sent_everyday": "The monk spent the morning copying old manuscripts.",
             "sent_gaming": "The monk class relies on fast punches instead of weapons."},
    "avatar": {"sent_everyday": "Her avatar on the forum is a small green bird.",
               "sent_gaming": "He changed his avatar before entering the lobby."},
    "flex": {"sent_everyday": "He flexed his fingers before starting to type.",
             "sent_gaming": "She can flex onto any role the team still needs."},
    "cooldown": {"sent_everyday": "The engine needs a cooldown before you restart it.",
                 "sent_gaming": "Wait for the cooldown before you use that ability again."},
    "fodder": {"sent_everyday": "The old newspapers were used as fodder for the fire.",
               "sent_gaming": "He fed cheap units as fodder to level up his main one."},
    # ---------------- loan_shift ----------------
    "spawn": {"sent_everyday": "Frogs spawn in the pond every spring.",
              "sent_gaming": "The minions spawn again thirty seconds after the wave dies."},
    "aggro": {"sent_everyday": "The crowd turned aggro when the band cancelled.",
              "sent_gaming": "The boss dropped aggro after the tank used his taunt."},
    "cheese": {"sent_everyday": "He sliced the cheese and put it on the bread.",
               "sent_gaming": "They cheesed the final round with a fast barracks push."},
    "smurf": {"sent_everyday": "The smurf village appeared in the cartoon again.",
              "sent_gaming": "That account is a smurf playing far below his real rank."},
    "dunk": {"sent_everyday": "He dunked the biscuit into his tea.",
             "sent_gaming": "Their mid laner dunked on us with a triple kill."},
    "brick": {"sent_everyday": "A loose brick fell from the old wall.",
              "sent_gaming": "He bricked every shot in the second half."},
    "blitz": {"sent_everyday": "The blitz lasted three weeks before the city fell.",
              "sent_gaming": "They opened with a blitz and took two towers early."},
    "season": {"sent_everyday": "The rainy season starts in June here.",
               "sent_gaming": "The new season resets everyone's rank next week."},
    "turtle": {"sent_everyday": "A turtle crossed the road very slowly.",
               "sent_gaming": "They turtled behind their towers instead of fighting."},
    "fold": {"sent_everyday": "She helped him fold the laundry.",
             "sent_gaming": "He folded when the river card missed his draw."},
    "stagger": {"sent_everyday": "The drunk man began to stagger toward the door.",
                "sent_gaming": "The stun made the enemy stagger and drop his shield."},
    "parry": {"sent_everyday": "He learned to parry in his first fencing lesson.",
              "sent_gaming": "A perfectly timed parry opens the boss for a counter."},
    "flank": {"sent_everyday": "The soldiers moved to flank the enemy camp.",
              "sent_gaming": "She flanked through the jungle and caught their carry."},
    "bracket": {"sent_everyday": "Put the total in the bracket at the end of the line.",
                "sent_gaming": "He was placed in a higher bracket after five straight wins."},
    "roster": {"sent_everyday": "The coach wrote the roster on the whiteboard.",
               "sent_gaming": "Their roster only has two reliable supports."},
    "rage": {"sent_everyday": "He shook with rage after the argument.",
             "sent_gaming": "The warrior builds rage by taking damage."},
    "extract": {"sent_everyday": "The machine can extract oil from the seeds.",
                "sent_gaming": "We should extract before the timer runs out."},
    # ---------------- metaphor ----------------
    "snowball": {"sent_everyday": "The snowball grew as it rolled down the hill.",
                 "sent_gaming": "Once they snowballed the lead, the game was over."},
    "kite": {"sent_everyday": "The boy flew a red kite above the field.",
             "sent_gaming": "He kited the melee champion around the tower."},
    "poke": {"sent_everyday": "She gave him a poke in the ribs.",
             "sent_gaming": "Their mage kept poking us from behind the minions."},
    "burst": {"sent_everyday": "The pipe burst and flooded the kitchen.",
              "sent_gaming": "Their assassin has enough burst to delete our carry."},
    "tilt": {"sent_everyday": "The picture tilts to the right a little.",
             "sent_gaming": "He was clearly tilted and missed every skill shot."},
    "backdoor": {"sent_everyday": "They entered through the backdoor of the shop.",
                 "sent_gaming": "They backdoored the base while we fought at baron."},
    "clutch": {"sent_everyday": "He stepped on the clutch and shifted gears.",
               "sent_gaming": "She clutched the round with a one versus three."},
    "wipe": {"sent_everyday": "Use a cloth to wipe the table.",
             "sent_gaming": "The boss wiped the whole raid in the second phase."},
    "grind": {"sent_everyday": "She used the mill to grind the coffee beans.",
              "sent_gaming": "He grinded the same dungeon for a week."},
    "whale": {"sent_everyday": "A whale surfaced next to the boat.",
              "sent_gaming": "One whale funded the entire server this month."},
    "token": {"sent_everyday": "He dropped a token into the slot machine.",
              "sent_gaming": "That spell creates two tokens that block for you."},
    "ward": {"sent_everyday": "The nurse checked every ward before midnight.",
             "sent_gaming": "She warded the river before the objective spawned."},
    "grief": {"sent_everyday": "He could not hide his grief at the funeral.",
              "sent_gaming": "He kept griefing by walking into the enemy tower."},
    "troll": {"sent_everyday": "The troll in the story guards a stone bridge.",
              "sent_gaming": "That troll spent the whole match flaming in chat."},
    "headshot": {"sent_everyday": "The photographer framed a clean headshot for the file.",
                 "sent_gaming": "He landed a headshot through the smoke."},
    # ---------------- metonymy ----------------
    "ace": {"sent_everyday": "He drew an ace and took the trick.",
            "sent_gaming": "The ace came in the final round of the match."},
    "loot": {"sent_everyday": "The soldiers divided the loot after the raid.",
             "sent_gaming": "Check the loot before you leave the dungeon."},
    "skin": {"sent_everyday": "The skin on his hands was dry from the cold.",
             "sent_gaming": "She bought a new skin for her main champion."},
    "ladder": {"sent_everyday": "He climbed the ladder to fix the roof.",
               "sent_gaming": "She grinded the ladder all weekend."},
    "threat": {"sent_everyday": "The storm posed a real threat to the village.",
               "sent_gaming": "The tank pulled threat off the healer."},
    "kit": {"sent_everyday": "He packed a small first aid kit for the hike.",
            "sent_gaming": "That kit gives her a shield and a short dash."},
    "ping": {"sent_everyday": "She heard a ping from her phone across the room.",
             "sent_gaming": "My ping spiked so I could not land any skill."},
    "box": {"sent_everyday": "He put the tools back in the wooden box.",
            "sent_gaming": "She opened a supply box behind the ridge."},
    "scope": {"sent_everyday": "The scope of the project grew after the review.",
              "sent_gaming": "He scoped the long corridor and waited."},
    "boost": {"sent_everyday": "The new ad campaign gave sales a boost.",
              "sent_gaming": "He paid for a boost to reach diamond."},
    "dust": {"sent_everyday": "A layer of dust covered the old shelf.",
             "sent_gaming": "She used dust to upgrade the weapon one more level."},
    "pool": {"sent_everyday": "The children swam in the pool all afternoon.",
             "sent_gaming": "The limited pool only had three five star units."},
    "host": {"sent_everyday": "The host greeted every guest at the door.",
             "sent_gaming": "The host closed the lobby after the last match."},
    # ---------------- narrowing ----------------
    "camp": {"sent_everyday": "They set up camp beside the river.",
             "sent_gaming": "He camped the brush and waited for a rotation."},
    "push": {"sent_everyday": "She gave the door a hard push.",
             "sent_gaming": "We should push the bottom tower before recalling."},
    "rush": {"sent_everyday": "There was a rush at the ticket counter.",
             "sent_gaming": "They rushed the mid lane right after the spawn."},
    "lag": {"sent_everyday": "There was a lag between the two events.",
            "sent_gaming": "The lag made every ability land a second late."},
    "combo": {"sent_everyday": "The meal deal includes a drink and a combo.",
              "sent_gaming": "Learn the combo before you try it in ranked."},
    "stun": {"sent_everyday": "The news seemed to stun the whole room.",
             "sent_gaming": "The stun lasts long enough for a full combo."},
    "read": {"sent_everyday": "He read the letter twice before answering.",
             "sent_gaming": "She read the jungle path and counter ganked."},
    "patch": {"sent_everyday": "He sewed a patch onto the torn jacket.",
              "sent_gaming": "This patch nerfed the strongest marksman."},
    "dive": {"sent_everyday": "He learned to dive during the summer holiday.",
             "sent_gaming": "They dived the tower and traded one for one."},
    "mount": {"sent_everyday": "They reached the mount before sunrise.",
              "sent_gaming": "Her mount made traveling between zones much faster."},
    "pet": {"sent_everyday": "The pet slept beside the fireplace.",
            "sent_gaming": "His pet attacks whatever he attacks first."},
    "harass": {"sent_everyday": "The company was accused of harassing its staff.",
               "sent_gaming": "She harassed the enemy carry out of the lane."},
    "stack": {"sent_everyday": "He stacked the chairs against the wall.",
              "sent_gaming": "You should stack the camp before the objective spawns."},
    "bomb": {"sent_everyday": "The bomb was found in an empty building.",
             "sent_gaming": "She planted the bomb at the far site."},
    "cover": {"sent_everyday": "He used a cloth to cover the table.",
              "sent_gaming": "Cover me while I plant the spike."},
    "hold": {"sent_everyday": "Please hold the door for a moment.",
             "sent_gaming": "Hold the angle until the rest of the team rotates."},
    "class": {"sent_everyday": "The whole class went to the museum.",
              "sent_gaming": "That class has the highest base armor in the game."},
    "spell": {"sent_everyday": "He could not spell the word correctly.",
              "sent_gaming": "That spell costs more mana than the other one."},
    "quest": {"sent_everyday": "Their quest for the missing map took years.",
              "sent_gaming": "The quest rewards a weapon you cannot buy."},
    "wave": {"sent_everyday": "A big wave hit the pier at noon.",
             "sent_gaming": "Clear the wave before you walk into the river."},
    "deck": {"sent_everyday": "They sat on the deck and watched the sunset.",
             "sent_gaming": "His deck wins by stalling until the late turns."},
}


if __name__ == "__main__":
    print(f"第二句语料：{len(SENT2)} 个术语 × 2 句 = {len(SENT2)*2} 句")
