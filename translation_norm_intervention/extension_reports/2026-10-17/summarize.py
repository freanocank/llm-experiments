"""Post-run descriptive tables and explicitly selected Agent case notes.

Reads immutable raw runs; does not infer, select new conditions, or rate all cases.
"""
from __future__ import annotations

import csv
import hashlib
import json
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUNS = {
    '7b': '2026-10-17_7b_fixed_transfer_01',
    'sentence': '2026-10-17_sentence_transfer_01',
    'restoration': '2026-10-17_geometry_restoration_01',
}
NOTES = {
    ('7b', 'palm_tree_02'): '棕榈→棕榈树：词形细化，不是新义项。',
    ('7b', 'palm_hand_01'): '手掌→掌心：同一手部义项内的措辞变化。',
    ('7b', 'seal_animal_03'): '海狮→海豹：动物名称不同，不是印章→动物的义项修复。',
    ('sentence', 'bank_finance_03'): '把现金存入→把钱存进：措辞变化。',
    ('sentence', 'crane_machine_03'): 'L7×0.5将吊车改为吊篮；L3×2只改变“建筑工地”的措辞。',
    ('sentence', 'crane_bird_01'): '句式调整；可以观察流畅度变化，不能据此推算整体质量。',
    ('sentence', 'match_sport_01'): '决赛赛→决赛：去掉重复字。',
    ('sentence', 'date_fruit_01'): '枣→苹果：改变目标水果名称。',
    ('sentence', 'palm_tree_02'): '基线量词已错；缩小条件又把果实改写成树，不能把基线当金标准。',
    ('restoration', 'date_fruit_01'): '恢复葡萄只是回到错误基线；模长恢复也可能产生英文 dates。',
    ('restoration', 'palm_hand_03'): '手背／手掌／手心不同；精确回归基线计数不等于语义质量排序。',
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    result = {'scope': 'Post-run descriptive summaries on the same 60 exposed synthetic cases.',
              'layer_indexing': 'zero_based', 'runs': {}, 'restoration_all_cases': []}
    review = []
    for kind, run_id in RUNS.items():
        run = ROOT / 'runs' / run_id
        source = run / 'results.jsonl'
        rows = [json.loads(line) for line in source.read_text().splitlines()]
        cases = {c['id']: c for c in (json.loads(line) for line in (run/'frozen/cases.jsonl').read_text().splitlines())}
        baselines = {r['sample_id']: r for r in rows if r['phase'] == 'baseline'}
        stats = {'run_id': run_id, 'records': len(rows), 'source_sha256': sha(source),
                 'independent_audit': json.loads((run/'independent-audit.json').read_text()),
                 'target_conditions': []}
        for layer, alpha in [(7, .5), (3, 2.)]:
            for split in ['exploration', 'validation']:
                group = [r for r in rows if r['condition_kind'] == 'target'
                         and r['layer'] == layer and r['alpha'] == alpha and r['split'] == split]
                if group:
                    stats['target_conditions'].append({'layer': layer, 'alpha': alpha, 'split': split,
                        'records': len(group), 'output_changed': sum(r['output_changed'] for r in group),
                        'mean_first_kl': statistics.mean(r['distribution_vs_baseline']['kl_clean_to_changed'] for r in group)})
        result['runs'][kind] = stats
        if kind == 'restoration':
            for role, phase, count in [('source', 'restoration', 60), ('readout', 'restoration', 60), ('final_readout', 'positive_control', 6)]:
                for layer, alpha in [(7, .5), (3, 2.)]:
                    by_mode = {}
                    for mode in ['none', 'norm', 'direction', 'full']:
                        group = [r for r in rows if r.get('restore_role') == role and r['phase'] == phase
                                 and r['layer'] == layer and r['alpha'] == alpha and r.get('restore_mode') == mode]
                        assert len(group) == count, (role, layer, mode, len(group))
                        by_mode[mode] = {r['sample_id']: r for r in group}
                        result['restoration_all_cases'].append({'role': role, 'layer': layer, 'alpha': alpha,
                            'mode': mode, 'records': count, 'output_changed': sum(r['output_changed'] for r in group),
                            'mean_first_kl': statistics.mean(r['distribution_vs_baseline']['kl_clean_to_changed'] for r in group),
                            'median_max_logit_error': statistics.median(r['distribution_vs_baseline']['max_logit_error'] for r in group)})
                    if role == 'source':
                        result.setdefault('source_paired_norm_kl_lower_than_direction', []).append({
                            'layer': layer, 'alpha': alpha, 'cases': count,
                            'norm_lower': sum(by_mode['norm'][i]['distribution_vs_baseline']['kl_clean_to_changed']
                                              < by_mode['direction'][i]['distribution_vs_baseline']['kl_clean_to_changed']
                                              for i in by_mode['norm'])})
        for row in rows:
            note = NOTES.get((kind, row['sample_id']))
            if note is None or row['phase'] == 'baseline':
                continue
            if kind == 'restoration':
                if row.get('restore_role') != 'source':
                    continue
            elif row['condition_kind'] != 'target' or not row['output_changed']:
                continue
            case = cases[row['sample_id']]
            review.append({'batch': kind, 'record_id': row['record_id'], 'sample_id': row['sample_id'],
                'split': row['split'], 'source': case.get('source_original', case['source']),
                'condition': row['condition_kind'], 'layer': row['layer'], 'alpha': row['alpha'],
                'baseline': baselines[row['sample_id']]['generation']['text'], 'output': row['generation']['text'],
                'agent_note_zh': note, 'review_type': 'posthoc_selected_nonblind_agent_reading',
                'human_rating': ''})
    result['main_records_total'] = sum(s['records'] for s in result['runs'].values())
    result['selected_case_review_rows'] = len(review)
    result['analysis_code_sha256'] = sha(Path(__file__))
    (HERE/'descriptive-summary.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+'\n')
    with (HERE/'selected-case-review.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(review[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(review)
    print(json.dumps({'records': result['main_records_total'], 'selected_review_rows': len(review),
                      'paired_norm': result['source_paired_norm_kl_lower_than_direction']}))


if __name__ == '__main__':
    main()
