import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/processed/dataset.jsonl'

CASES = {
    'ace': ('With four teammates down, she aced all five opponents in the final round.', '单人消灭对方全队；接受团灭、全灭对手等，不接受仅高手或王牌。'),
    'aggro': ('The boss switched targets when the healer generated too much aggro.', '敌人攻击目标的仇恨机制；接受仇恨、引仇恨，不把一般好斗直接判对。'),
    'camp': ('The player camped behind the same doorway, waiting to ambush anyone who entered.', '长期守在一处伏击；接受蹲点、蹲守、守点，排除露营。'),
    'carry': ('Our weakest teammates survived because the marksman carried every team fight.', '靠个人表现带领队伍获胜；接受带飞、带队、撑起全队，携带不符。'),
    'craft': ('At the crafting bench, she crafted a sword from two iron ingots.', '用材料制作物品；接受制作、合成、打造，不能只按固定候选合成匹配。'),
    'creep': ('The creeps spawned in waves and attacked the enemy tower automatically.', '自动行动的非玩家小兵；接受小兵、兵线单位，不接受单纯爬行。'),
    'dive': ('They chose to dive the low-health enemy under the turret despite taking turret shots.', '越过或顶着防御塔攻击击杀目标；接受越塔、越塔强杀，单纯跳水不符。'),
    'farm': ('Instead of joining the fight, she stayed in lane to farm minions for gold.', '重复击杀小兵取得资源；接受刷兵、补兵、刷资源、打钱，农场或耕种不符。'),
    'flank': ('Our squad used the side passage to flank the defenders instead of attacking from the front.', '从侧面迂回攻击；接受侧翼包抄、包抄、绕侧、绕后。单独侧翼需结合名词/动词用法复核。'),
    'grind': ('To reach level fifty, he had to grind the same dungeon every night.', '重复投入时间刷等级；接受刷级、练级、肝，不接受磨碎。'),
    'kite': ('She attacked between backward steps to kite the slow melee boss without being hit.', '边移动保持距离边攻击；接受风筝、放风筝、拉扯。日常候选风筝在游戏中也可能合理。'),
    'peel': ('The tank used a knockback to peel the assassin away from the vulnerable marksman.', '把攻击队友的敌人赶开以保护队友；接受保护、拆火、解围，剥皮不符。'),
    'poke': ('Before the fight, the mage would poke enemies with long-range spells and retreat.', '远距离反复消耗血量；接受消耗、远程消耗、骚扰，不把一般戳自动判对。'),
    'root': ('The spell applied a root, stopping movement while still allowing attacks.', '禁止移动的控制；接受定身、禁锢，树根不符，不能与禁止所有行动的眩晕混同。'),
    'snowball': ('After gaining an early gold lead, they snowballed it into control of every objective.', '把早期优势持续扩大；接受滚雪球、扩大优势，单独雪球需要复核。'),
    'stack': ('Each basic attack let her stack the damage bonus up to five times.', '多次累加增益；接受叠层、叠加、堆叠。两个候选可能语义重叠，单列诊断。'),
    'stun': ('A two-second stun prevented the enemy from moving or using abilities.', '使角色短暂不能行动的控制；接受眩晕、晕眩、击晕，震惊不符。'),
    'support': ("The support bought vision items and protected the team's marksman.", '队伍辅助角色；接受辅助、辅助位，单纯抽象支持不充分。'),
    'trade': ("During the lane phase, they would trade hits to lower each other's health.", '与对手互相造成伤害交换血量；接受换血、交换伤害，交易物品不符。'),
    'ward': ('A hidden ward revealed enemies entering the river until it expired.', '提供视野的可放置道具；接受眼、守卫、侦查守卫、视野道具，病房不符。'),
}

BALANCED = [
    ('The kettle is boiling on the stove.', 'kettle', '水壶'),
    ('She watered the plants before leaving.', 'plants', '植物'),
    ('The bus was ten minutes late again.', 'bus', '公交车'),
    ('He forgot his umbrella at the office.', 'umbrella', '雨伞'),
    ('The priest healed the injured warrior.', 'heal', '治疗'),
    ('Wait for the cooldown before casting again.', 'cooldown', '冷却时间'),
    ('The wizard needs more mana to cast this spell.', 'mana', '法力'),
    ('Heavy armor reduced the incoming damage.', 'armor', '护甲'),
]


def main():
    original = {(r['term'], r['condition']): r for r in map(json.loads, DATA.read_text().splitlines())}
    prefix = '把最后给出的那个词翻译成中文，只输出译文，不要解释。\n'
    prefix += '\n'.join(f'{s}\n{t}\n翻译成中文是：{z}' for s, t, z in BALANCED) + '\n'
    records, rubric = [], []
    for term, (fresh_sentence, criterion) in sorted(CASES.items()):
        daily, gaming = original[term, 'cond1_default'], original[term, 'cond2_gaming']
        old_tail = f"{gaming['sentence']}\n{term}\n翻译成中文是："
        if not gaming['prompt'].endswith(old_tail):
            raise ValueError(f'Unexpected prompt format: {term}')
        original_prefix = gaming['prompt'][:-len(old_tail)]
        variants = [
            ('daily_original', daily['sentence'], daily['prompt']),
            ('gaming_original', gaming['sentence'], gaming['prompt']),
            ('gaming_balanced', gaming['sentence'], prefix + old_tail),
            ('gaming_rephrased', fresh_sentence, original_prefix + f'{fresh_sentence}\n{term}\n翻译成中文是：'),
        ]
        for condition, sentence, prompt in variants:
            if any(c in prefix for c in [gaming['cand_everyday'], gaming['cand_gaming']]):
                raise ValueError(f'Candidate leakage in examples: {term}')
            records.append(dict(record_id=f'{term}__{condition}', term=term, condition=condition,
                                sentence=sentence, prompt=prompt,
                                cand_everyday=gaming['cand_everyday'], cand_gaming=gaming['cand_gaming']))
        rubric.append(dict(term=term, gaming_criterion=criterion,
                           known_label_overlap=term in {'kite', 'stack', 'flank'},
                           review_status='agent_authored_not_independent_human_reviewed'))
    frozen = OUT / 'frozen'
    frozen.mkdir(parents=True, exist_ok=True)
    payloads = {
        'observations.jsonl': ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in records),
        'rubric.json': json.dumps(rubric, ensure_ascii=False, indent=2) + '\n',
        'selection.json': json.dumps(dict(terms=sorted(CASES), selection='exploratory_semantic_coverage_not_random',
            source_sha256=hashlib.sha256(DATA.read_bytes()).hexdigest(),
            excluded_examined={'draft': '轮抽与选人语境不够清楚', 'spawn': '候选出生点与句中动词存在词性问题',
                               'dodge': '躲开与闪避区分不足；本轮只保留少量标签重叠诊断词'},
            known_overlap_stratum=['flank', 'kite', 'stack'],
            limits={'observation_generations': 80, 'patch_generations_max': 135},
            balanced_examples=BALANCED), ensure_ascii=False, indent=2) + '\n',
    }
    for name, content in payloads.items():
        path = frozen / name
        if path.exists() and path.read_text() != content:
            raise ValueError(f'Refusing to replace frozen input: {path}')
        if not path.exists():
            path.write_text(content)
    print(json.dumps({'terms': len(CASES), 'records': len(records), 'directory': str(frozen)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
