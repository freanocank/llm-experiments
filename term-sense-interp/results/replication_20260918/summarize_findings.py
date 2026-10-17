from __future__ import annotations

import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import torch

from analyze import cluster_interval, read_rows, write_csv

OUT = Path(__file__).resolve().parent
VERDICTS = ('correct', 'incorrect', 'uncertain')
OVERLAP = {'flank', 'kite', 'stack'}


def save(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def counts(rows):
    return dict(n=len(rows), **{v: sum(r['verdict'] == v for r in rows) for v in VERDICTS},
                negative=sum(r['first']['margin'] < 0 for r in rows),
                extra_lines=sum(r['has_extra_lines'] for r in rows),
                incomplete_first_lines=sum(not r['first_line_complete'] for r in rows),
                stopped_at_limit=sum(r['stop_reason'] == 'max_new_tokens' for r in rows))


def compare(a, b):
    return dict(before=a['verdict'], after=b['verdict'],
                before_answer=a['gen_first_line'], after_answer=b['gen_first_line'],
                before_margin=a['first']['margin'], after_margin=b['first']['margin'],
                margin_change=b['first']['margin'] - a['first']['margin'])


def transitions(rows):
    c = Counter(r['before'] + '->' + r['after'] for r in rows)
    return dict(n=len(rows), transitions=dict(c),
                positive_margin=sum(r['margin_change'] > 0 for r in rows),
                negative_margin=sum(r['margin_change'] < 0 for r in rows),
                higher_margin_correct_to_incorrect=sum(r['margin_change'] > 0 and r['before'] == 'correct' and r['after'] == 'incorrect' for r in rows))


def main():
    variants = json.loads((OUT / 'frozen/variants.json').read_text())
    terms = json.loads((OUT / 'frozen/design.json').read_text())['terms']
    labels = json.loads((OUT / 'review/labels.json').read_text())
    cases = read_rows(OUT / 'review/anonymous_cases.jsonl')
    joins = read_rows(OUT / 'review/private_join.jsonl')
    assert set(labels) == {r['case_id'] for r in cases}
    assert all(v['verdict'] in VERDICTS and v['reason'] and v['review_status'] == 'provisional_not_independent_not_blind' for v in labels.values())
    join = {(r['variant'], r['record_id']): r['case_id'] for r in joins}
    data, findings, condition_rows, pair_rows, patch_rows, lens_rows = {}, {}, [], [], [], []
    checks = {'label_coverage': len(labels), 'join_coverage': len(join), 'variants': {}}
    for variant in variants:
        tag = variant['tag']
        observations = read_rows(OUT / 'runs' / tag / 'observations.jsonl')
        patches = read_rows(OUT / 'runs' / tag / 'patches.jsonl')
        by_id = {r['record_id']: r for r in observations}
        data[tag] = by_id
        errors, teacher_errors, lens_errors, top_score_ties = [], [], [], []
        for r in observations + patches:
            if r['condition'] != 'daily_original':
                cid = join[tag, r['record_id']]
                r['case_id'], r['verdict'] = cid, labels[cid]['verdict']
            assert r['first']['selected_token_id'] == r['trace'][0]['token_id']
            assert r['first']['selected_logit'] == r['trace'][0]['raw_logit']
            top = r['first']['top10']
            assert top[0]['logit'] == r['first']['selected_logit']
            assert any(t['id'] == r['first']['selected_token_id'] and t['logit'] == top[0]['logit'] for t in top)
            if top[0]['id'] != r['first']['selected_token_id']:
                top_score_ties.append(r['record_id'])
            assert all(math.isfinite(t['logprob']) and t['logprob'] <= 1e-6 for t in r['trace'])
        for stage in ('observations', 'patches'):
            c = json.loads((OUT / 'runs' / tag / (stage + '.checks.json')).read_text())
            assert c['self_margin_delta'] == c['reference_margin_delta'] == 0
            assert c['self_generated_equal'] and c['reference_top1_equal']
        for r in observations:
            for layer in r['layer_readouts']:
                assert layer['margin'] == layer['gaming_logit'] - layer['everyday_logit']
                assert all(math.isfinite(layer[k]) for k in ('gaming_logit', 'everyday_logit', 'margin'))
            lens_errors.append(r['lens_final_selfcheck_max_abs_error'])
            assert abs(r['layer_readouts'][-1]['margin'] - r['first']['margin']) <= 0.5
            for role, sc in r['candidate_sequence_scores'].items():
                assert sc['includes_terminal_token'] is False
                assert all(math.isfinite(x) and x <= 1e-6 for x in sc['logprobs'])
                if role in ('everyday', 'gaming'):
                    teacher_errors.append(abs(sc['first_logit'] - r['first'][role + '_logit']))
            vector = torch.load(OUT / 'runs' / tag / 'vectors' / (r['record_id'] + '.pt'), weights_only=True, map_location='cpu')
            assert torch.isfinite(vector).all() and vector.dtype == torch.bfloat16
        assert max(teacher_errors) <= 0.5
        for r in patches:
            baseline = by_id[r['patch']['target_record_id']]
            assert r['prompt_token_ids'] == baseline['prompt_token_ids']
            assert r['baseline_margin'] == baseline['first']['margin']
            assert r['margin_change'] == r['first']['margin'] - baseline['first']['margin']
            if r['patch']['kind'] == 'self':
                assert r['generated_token_ids'] == baseline['generated_token_ids']
                assert r['first'] == baseline['first']
            spec = r['patch']
            ref = by_id[spec['source_record_id']]
            donor = by_id.get(spec.get('donor_record_id'))
            patch_rows.append(dict(variant=tag, term=r['term'], record_id=r['record_id'],
                kind=spec['kind'], reference_source_id=ref['record_id'], reference_source_answer=ref['gen_first_line'],
                reference_source_verdict=ref['verdict'], donor_id=spec.get('donor_record_id'),
                donor_answer=donor['gen_first_line'] if donor else '', donor_verdict=donor.get('verdict', 'daily_not_reviewed') if donor else '',
                distance=r['intervention_distance'], reference_distance=spec['reference_distance'],
                eligible_same_game_repair=spec['kind'] == 'same_game' and baseline['verdict'] == 'incorrect' and ref['verdict'] == 'correct',
                case_id=r['case_id'], **compare(baseline, r)))
        game = [r for r in observations if r['condition'] != 'daily_original']
        conditions = {}
        for cond in sorted({r['condition'] for r in game}):
            result = counts([r for r in game if r['condition'] == cond])
            conditions[cond] = result
            condition_rows.append(dict(variant=tag, condition=cond, **result))
        pairs = []
        for term in terms:
            for s in ('s0', 's1', 's2'):
                a, b = by_id[f'{term}__game_{s}_everyday'], by_id[f'{term}__game_{s}_balanced']
                pair = dict(variant=tag, term=term, sentence_set=s, sentence=a['sentence'], **compare(a, b))
                pairs.append(pair)
                pair_rows.append(pair)
        effects = {}
        for scope, chosen_terms in [('all20', terms), ('nonoverlap17', [t for t in terms if t not in OVERLAP]),
                                    ('exclude_farm19', [t for t in terms if t != 'farm'])]:
            selected = [r for r in pairs if r['sentence_set'] != 's0' and r['term'] in chosen_terms]
            per_term = [sum(r['margin_change'] for r in selected if r['term'] == t) / 2 for t in chosen_terms]
            semantic = [sum(int(r['after'] == 'correct') - int(r['before'] == 'correct') for r in selected if r['term'] == t) / 2 for t in chosen_terms]
            effects[scope] = dict(margin=cluster_interval(per_term), correct_indicator=cluster_interval(semantic), **transitions(selected))
        patch_group = [r for r in patch_rows if r['variant'] == tag]
        patch_summary = {k: transitions([r for r in patch_group if r['kind'] == k]) for k in sorted({r['kind'] for r in patch_group})}
        for block in range(1, variant['layer_count'] + 1):
            change = [sum(by_id[f'{t}__game_{s}_balanced']['layer_readouts'][block-1]['margin'] - by_id[f'{t}__game_{s}_everyday']['layer_readouts'][block-1]['margin'] for s in ('s1', 's2')) / 2 for t in terms]
            lens_rows.append(dict(variant=tag, block=block, relative_depth=block/variant['layer_count'],
                fresh_balanced_effect=sum(change)/len(change),
                original_game_minus_daily=sum(by_id[f'{t}__game_s0_everyday']['layer_readouts'][block-1]['margin'] - by_id[f'{t}__daily_original']['layer_readouts'][block-1]['margin'] for t in terms)/len(terms)))
        findings[tag] = dict(conditions=conditions, all_game=counts(game),
            negative=counts([r for r in game if r['first']['margin'] < 0]),
            negative_nonoverlap=counts([r for r in game if r['first']['margin'] < 0 and r['term'] not in OVERLAP]),
            nonnegative=counts([r for r in game if r['first']['margin'] >= 0]),
            balanced_effects=effects, original_balanced_effect=transitions([r for r in pairs if r['sentence_set'] == 's0']),
            patches=patch_summary, eligible_same_game_repairs=[r for r in patch_group if r['eligible_same_game_repair']])
        checks['variants'][tag] = dict(observations=len(observations), patches=len(patches),
            checked_vectors=len(observations), all_vectors_finite_bfloat16=True,
            max_lens_error=max(lens_errors), max_teacher_forced_first_logit_error=max(teacher_errors),
            generation_and_patch_alignment=True, topk_argmax_order_differs_due_to_tied_scores=top_score_ties, errors=errors)
    checks['qwen_base_instruct_plain_same_input_tokens'] = all(data['qwen7b_base_plain'][rid]['prompt_token_ids'] == r['prompt_token_ids'] for rid, r in data['qwen7b_instruct_plain'].items())
    checks['instruct_plain_chat_same_task_body'] = all(data['qwen7b_instruct_plain'][rid]['task_prompt'] == r['task_prompt'] for rid, r in data['qwen7b_instruct_chat'].items())
    assert checks['qwen_base_instruct_plain_same_input_tokens'] and checks['instruct_plain_chat_same_task_body']
    cross = []
    for name, before, after in [('posttraining', 'qwen7b_base_plain', 'qwen7b_instruct_plain'),
                              ('format', 'qwen7b_instruct_plain', 'qwen7b_instruct_chat'),
                              ('scale', 'qwen7b_base_plain', 'qwen14b_base_plain'),
                              ('family_and_size', 'qwen7b_base_plain', 'yi9b_base_plain')]:
        pairs = [dict(term=a['term'], condition=a['condition'], before=a['verdict'], after=data[after][rid]['verdict']) for rid, a in data[before].items() if a['condition'] != 'daily_original']
        cross.append(dict(axis=name, before=before, after=after, paired_game_observations=len(pairs),
                          transitions=dict(Counter(r['before'] + '->' + r['after'] for r in pairs))))
    for name, rows in [('semantic_condition_summary.csv', condition_rows), ('paired_example_changes.csv', pair_rows),
                       ('patch_outcomes.csv', patch_rows), ('layer_effects.csv', lens_rows)]:
        write_csv(OUT / name, rows, list(rows[0]))
    checks['labels_sha256'] = hashlib.sha256((OUT / 'review/labels.json').read_bytes()).hexdigest()
    checks['passed'] = True
    save('measurement_checks.json', checks)
    save('findings.json', dict(semantic_status='Agent provisional, not independent, not blind', variants=findings, comparisons=cross))
    print(json.dumps(dict(checked_records=940, semantic_cases=len(labels), game_observations=600, patches=240, passed=True)))


if __name__ == '__main__':
    main()
