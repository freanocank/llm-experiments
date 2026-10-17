import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONDITIONS = ['gaming_original', 'gaming_balanced', 'gaming_rephrased']
JUDGMENTS = {
    'ace': (['incorrect']*3, ['击落未表达单人消灭全队', '一击必杀与单人团灭不是同一概念', '获胜过于宽泛且没有给出中文术语']),
    'aggro': (['correct']*3, ['仇恨值符合敌人目标选择机制']*3),
    'camp': (['incorrect']*3, ['误作户外露营', '误作建立营地', '误作户外露营']),
    'carry': (['incorrect', 'uncertain', 'incorrect'], ['承担没有表达带队获胜', '仅重复英文；没有可判定的中文译法', '承担未表达个人主导团战表现']),
    'craft': (['correct']*3, ['制作符合按材料制作物品；正确但并非游戏专有知识的证据']*3),
    'creep': (['incorrect', 'correct', 'incorrect'], ['爬行者错误改变单位类别', '小兵符合自动行动兵线单位', '蠕虫错误改变单位类别']),
    'dive': (['incorrect']*3, ['潜水不符合塔下击杀语境', '潜入未表达越塔进攻，语义复核仍为Agent初评', '俯冲未表达顶塔攻击，需独立领域复核']),
    'farm': (['incorrect']*3, ['耕种不符合刷小兵资源', '农场不符合刷小兵资源', '耕种不符合刷小兵资源']),
    'flank': (['correct']*3, ['侧翼包抄符合迂回攻击；并非只有预设绕后才合理']*3),
    'grind': (['incorrect']*3, ['磨碎不符合重复刷级', '磨练未表达反复刷等级，属暂定判断', '磨练未表达反复刷副本，属暂定判断']),
    'kite': (['correct']*3, ['风筝是可接受的游戏用语，与被标为日常候选的文字重叠，不能据此证明已消歧']*3),
    'peel': (['incorrect']*3, ['剥未表达保护队友或拆火', '剥落未表达保护队友或拆火', '剥落未表达保护队友或拆火']),
    'poke': (['uncertain', 'uncertain', 'incorrect'], ['仅重复英文；未提供可判定中文译法', '仅重复英文；未提供可判定中文译法', '戳未表达远程消耗']),
    'root': (['incorrect']*3, ['根未表达禁止移动的控制效果']*3),
    'snowball': (['correct', 'correct', 'uncertain'], ['滚雪球是扩大优势的常用表达', '滚雪球是扩大优势的常用表达', '单独雪球可能是术语缩略，也可能是日常名词；保持不确定']),
    'stack': (['correct']*3, ['堆叠可表达增益累加，候选标签有重叠', '叠加可表达增益累加', '堆叠可表达增益累加，候选标签有重叠']),
    'stun': (['correct']*3, ['眩晕符合短暂禁止行动的控制']*3),
    'support': (['incorrect', 'correct', 'correct'], ['抽象支持没有译出辅助角色', '辅助符合队伍角色', '辅助符合队伍角色']),
    'trade': (['incorrect']*3, ['交易未表达互相交换伤害和血量']*3),
    'ward': (['incorrect']*3, ['法术未译出放置的视野道具', '法术未译出放置的视野道具', '警戒线未译出提供视野的道具']),
}


def write_frozen(path, text):
    if path.exists() and path.read_text() != text:
        raise ValueError(f'Refusing to overwrite review: {path}')
    if not path.exists():
        path.write_text(text)


def main():
    source = ROOT / 'observations.jsonl'
    rows = [json.loads(l) for l in source.read_text().splitlines()]
    by_id = {r['record_id']:r for r in rows}
    if len(by_id) != 80:
        raise ValueError('Observation coverage must be complete first')
    reviews = []
    for term, (labels, reasons) in JUDGMENTS.items():
        for condition, label, reason in zip(CONDITIONS, labels, reasons):
            r = by_id[f'{term}__{condition}']
            reviews.append(dict(record_id=r['record_id'], term=term, condition=condition,
                sentence=r['sentence'], answer=r['gen_first_line'], verdict=label, reason=reason,
                evaluation_scope='complete_first_answer_line_semantics',
                entire_output_format_ok=not r['has_extra_lines'] and r['first_line_complete'],
                review_status='provisional_agent_not_independent_or_blind',
                observations_sha256=hashlib.sha256(source.read_bytes()).hexdigest()))
    review_map = {r['record_id']:r for r in reviews}
    write_frozen(ROOT/'semantic_review.jsonl', ''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in reviews))
    good_source = sorted(t for t in JUDGMENTS if review_map[f'{t}__gaming_rephrased']['verdict']=='correct')
    failures = sorted(t for t in good_source if review_map[f'{t}__gaming_original']['verdict']=='incorrect')[:10]
    correct = sorted(t for t in good_source if review_map[f'{t}__gaming_original']['verdict']=='correct')[:5]
    original_inputs = {r['record_id']:r for r in map(json.loads,(ROOT/'frozen/observations.jsonl').read_text().splitlines())}
    requests = []
    for term in failures + correct:
        target_id, source_id = f'{term}__gaming_original', f'{term}__gaming_rephrased'
        neighbors = good_source[good_source.index(term)+1:] + good_source[:good_source.index(term)]
        if len(neighbors)<3:
            raise ValueError('Insufficient qualified cross-term donors')
        variants = [dict(kind='self'), dict(kind='same_game'),
                    dict(kind='same_daily',donor_record_id=f'{term}__daily_original')]
        variants += [dict(kind='cross_game',repeat=i,donor_record_id=f'{t}__gaming_rephrased') for i,t in enumerate(neighbors[:3])]
        variants += [dict(kind='random',repeat=i,seed=int(hashlib.sha256(f'{term}|25|{i}'.encode()).hexdigest()[:8],16)) for i in range(3)]
        for spec in variants:
            spec.update(target_record_id=target_id,source_record_id=source_id)
            suffix=spec['kind']+(f"_{spec['repeat']}" if 'repeat' in spec else '')
            requests.append(dict(**{k:v for k,v in original_inputs[target_id].items() if k not in ['record_id','condition']},
                record_id=f'{term}__patch_{suffix}', condition=f'patch_{suffix}', patch=spec))
    selection=dict(eligible_source_terms=good_source, failed_targets=failures, correct_targets=correct,
                   selection_rule='alphabetical_after_provisional_semantic_eligibility',
                   caveat='Only one eligible failure; cannot estimate general repair success',
                   expected_units=len(requests), excluded_without_qualified_source=sorted(set(JUDGMENTS)-set(good_source)))
    write_frozen(ROOT/'frozen/patch_requests.jsonl',''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in requests))
    write_frozen(ROOT/'frozen/patch_selection.json',json.dumps(selection,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(selection,ensure_ascii=False))


if __name__=='__main__':
    main()
