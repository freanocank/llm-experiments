"""Second source-grounded review; never equate retrieval scores with correctness."""
from collections import Counter
from mine_coverage_preferences_20261003 import OUT
from replay_pilot_support_20260927 import read, save, utc

REASONS = {
 93: ('semantic_roles', 'known as the Last King限定[laloriaran_dynar]本人；候选该家族人称末代之王把称号赋给家族。原译他明确归于本人，并保留后续父亲、逃亡者与留守者等关系。'),
 94: ('not_a_reliable_pair', '被称为末代之王的省略主语可指前一角色，未确证成家族；女奴王和新兴国王虽不佳，不凭这些措辞造强偏好。'),
 95: ('not_a_reliable_pair', '疫情消退、前族群受创及当前人口主体关系保留。'),
 96: ('not_a_reliable_pair', '人口多数与文化变量完整，主要措辞差异。'),
 97: ('not_a_reliable_pair', '凭空消失在此也可作消失无踪的比喻，不能只因游戏有魔法就断定添加了传送机制。'),
 98: ('not_a_reliable_pair', '失踪无迹与消失无踪等义。'),
 99: ('not_a_reliable_pair', 'can then略压缩为随后，角色正确，没有重大角色互换。'),
 100: ('not_a_reliable_pair', '囚禁及决定处理违规关系都保留。'),
 101: ('not_a_reliable_pair', '赔付施受及战争损失对应。'),
 102: ('not_a_reliable_pair', '赔偿战争损失对应。'),
 103: ('not_a_reliable_pair', '接受条件、金额、收款人均正确，主要空格差异；没有运行解析证据不当功能破坏。'),
 104: ('not_a_reliable_pair', '条件及金币支付正确。'),
 105: ('not_a_reliable_pair', '继续存在措辞不自然，但执政角色及另外两项结果对应。'),
 106: ('not_a_reliable_pair', '三个战争结果完整对应。'),
 107: ('not_a_reliable_pair', '赔款方向及施法不限对应。'),
 108: ('not_a_reliable_pair', '赔款方向及施法不限对应。'),
 109: ('not_a_reliable_pair', '俘获施受和所属领地关系正确，子嗣/雏儿主要译法差异。'),
 110: ('not_a_reliable_pair', '绑架关系正确。'),
 111: ('not_a_reliable_pair', '产蛋和父亲骄傲关系正确。'),
 112: ('not_a_reliable_pair', '下蛋/生蛋等义，父亲骄傲关系正确。'),
 113: ('quantified_scope', '候选所有[prisoners]和被视为关系密切并被关押的[concubines]把关系密切及所处宫廷两项限制仅挂到第二组，前者成为所有囚犯。原文及原译的限制覆盖两组。'),
 114: ('duplicate_negative', '候选丢失forced限定，可疑但和113同源；本轮每条源文只收一个负例，采用113更明确的限制范围变化，不重复增权。'),
 115: ('not_a_reliable_pair', '此战争结果中的领土完整与remains intact可对应，角色未变。'),
 116: ('not_a_reliable_pair', '完整无损与赔款对应。'),
 117: ('not_a_reliable_pair', '无法索贡施受关系正确。'),
 118: ('not_a_reliable_pair', '无法征贡施受关系正确。'),
 119: ('not_a_reliable_pair', '赔款及桥梁保留对应。'),
 120: ('not_a_reliable_pair', 'remain in place作保留原址可对应，没有明确错误。'),
}


def main():
    rows = read(OUT / 'candidates-round2.json')
    assert len(rows) == 28 and set(REASONS) == {r['review_index'] for r in rows}
    reviewed = []
    for r in rows:
        kind, reason = REASONS[r['review_index']]
        reviewed.append({**r, 'decision': 'accept_pair' if r['review_index'] in [93, 113] else 'exclude_pair',
            'error_category': kind, 'review_reason': reason, 'reviewer': 'assistant_source_grounded_review',
            'independent_human_gold': False, 'target_rewrite': False})
    save(OUT / 'review-round2.json', reviewed, exclusive=True)
    all_rows = read(OUT / 'review-round1.json') + reviewed
    accepted = [r for r in all_rows if r['decision'] == 'accept_pair']
    assert len(accepted) == len({r['segment_id'] for r in accepted}) == 19
    counts = Counter(c for r in accepted for c in r['source_cues'])
    summary = {'utc': utc(), 'reviewed_candidates': 120, 'reviewed_sources': 92, 'accepted_sources': 19,
        'excluded_candidates': 101, 'accepted_cues': dict(counts),
        'minimum_new12_met': len(accepted) >= 12, 'minimum_long3_met': counts['long_80words'] >= 3,
        'minimum_multiroot3_met': counts['multiple_dynamic_entities'] >= 3,
        'human_gold': False, 'training': 'NOT_STARTED', 'no_candidate_chosen_by_heldout_score': True,
        'note': 'Cues are retrieval only. Actual actor error includes93 and10; many multi-root strings were already translated adequately.'}
    assert summary['minimum_new12_met'] and summary['minimum_long3_met'] and summary['minimum_multiroot3_met']
    save(OUT / 'accepted-before-template-cap.json', accepted, exclusive=True)
    save(OUT / 'review-summary.json', summary, exclusive=True)
    print(summary)


if __name__ == '__main__':
    main()
