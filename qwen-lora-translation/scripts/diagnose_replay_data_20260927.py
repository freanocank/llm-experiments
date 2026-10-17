"""Read-only scientific inputs; append-only post-test training-pool diagnosis.

Rules flag review candidates, not human translation error rates. No reference
rewrites, API calls, model scoring, or challenge-text reads are performed.
"""
import csv
import json
import re
from collections import Counter
from pathlib import Path

from corpus_rules import BRACKET, REFERENCE, ICON, MARKUP, normalized, syntax_flags
from sft_support import sha, utc

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'reports/replay-data-diagnosis-20260927'
TRAIN = ROOT / 'data/prepared/ek2-expanded-sft-v2-lore-ui/canonical/train_sft.jsonl'
VALID = ROOT / 'data/prepared/ek2-real-v0.1/canonical/valid.jsonl'
GRPO = ROOT / 'data/prepared/ek2-real-v0.1/canonical/train_grpo.jsonl'


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def save(name, value):
    with (REPORT / name).open('x') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')


def features(text):
    brackets = BRACKET.findall(text)
    return {'brackets': len(brackets),
            'functions': sum('(' in value for value in brackets),
            'complex': any('(' in value for value in brackets) or len(brackets) >= 4,
            'visible_words': len(re.findall(r'[A-Za-z]+', BRACKET.sub('', text)))}


def findings(source, target):
    sc, tc = Counter(BRACKET.findall(source)), Counter(BRACKET.findall(target))
    added, missing = tc-sc, sc-tc
    excess = max(added.values(), default=0)
    return {'syntax_review_flags': syntax_flags(source, target),
            'added_brackets': dict(added), 'missing_brackets': dict(missing),
            'large_dynamic_repetition': excess >= 3,
            'max_bracket_excess': excess,
            'not_human_error_rate': True}


def profile(data):
    return {'records': len(data), 'unique_ids': len({r['segment_id'] for r in data}),
            'unique_normalized_sources': len({normalized(r['source']) for r in data}),
            'groups': len({r['leakage_group_id'] for r in data}),
            'supervised_tokens': sum(r['tokens']['supervised'] for r in data),
            'rows_with_brackets': sum(features(r['source'])['brackets'] > 0 for r in data),
            'rows_with_function_calls': sum(features(r['source'])['functions'] > 0 for r in data),
            'complex_rows': sum(features(r['source'])['complex'] for r in data),
            'modules': dict(Counter(r['module'] for r in data)),
            'reference_syntax_review_rows': sum(bool(syntax_flags(r['source'], r['target'])) for r in data),
            'reference_repetition_review_rows': sum(findings(r['source'], r['target'])['large_dynamic_repetition'] for r in data)}


def main():
    REPORT.mkdir(exist_ok=False)
    train, valid, grpo = [rows(p) for p in (TRAIN, VALID, GRPO)]
    assert len(train) == 6928 and len(valid) == 200 and len(grpo) == 1003
    sources = [TRAIN, VALID, GRPO]
    summaries = {label: profile(data) for label, data in [('SFT6928', train), ('GRPO1003', grpo), ('valid200', valid)]}
    save('training-pool-features.json', [
        {'segment_id': r['segment_id'], 'group_id': r['leakage_group_id'],
         'module': r['module'], 'tokens': r['tokens'], **features(r['source']),
         'reference_checks': findings(r['source'], r['target'])} for r in train])
    group_index = {r['segment_id']: r for r in grpo}
    run_names = {'seed42': '2026-09-24_metricx_strong_sft_low_lr_01',
                 'seed43': '2026-09-27_metricx_half_lr_seed43_train_01',
                 'seed44': '2026-09-27_metricx_half_lr_seed44_train_01'}
    rollout_summary, evidence = {}, []
    for label, run_name in run_names.items():
        path = ROOT / 'runs' / run_name / 'outputs/rollouts.local.jsonl'
        sources.append(path)
        groups = rows(path); assert len(groups) == 1003
        counts = Counter()
        for group in groups:
            original = group_index[group['segment_id']]
            assert group['source'] == original['source'] and group['reference'] == original['target']
            assert len(group['candidates']) == 4
            for ci, candidate in enumerate(group['candidates']):
                f = findings(group['source'], candidate['raw_text'])
                bad = bool(f['syntax_review_flags']); pos = candidate['advantage'] > 0
                counts['candidates'] += 1
                counts['syntax_review_candidates'] += bad
                counts['positive_advantage'] += pos
                counts['syntax_review_and_positive_advantage'] += bad and pos
                counts['large_dynamic_repetition'] += f['large_dynamic_repetition']
                counts['large_dynamic_repetition_and_positive_advantage'] += f['large_dynamic_repetition'] and pos
                counts['length_caps'] += candidate['stop_reason'] != 'eos'
                if bad:
                    evidence.append({'seed': label, 'step': group['step'], 'candidate_index': ci,
                        'segment_id': group['segment_id'], 'source': group['source'],
                        'reference': group['reference'], 'translation': candidate['raw_text'],
                        'reward': candidate['reward'], 'advantage': candidate['advantage'],
                        'stop_reason': candidate['stop_reason'], **f})
        assert counts['candidates'] == 4012
        rollout_summary[label] = dict(counts)
    save('rollout-format-review-candidates.json', evidence)

    # Inspect the exposed test as diagnosis only, without selecting training IDs.
    test_path = ROOT / 'reports/independent-test300-20260927/comparison.local.json'
    exposed = json.loads(test_path.read_text()); sources.append(test_path)
    test_info = {'records': len(exposed), 'modules': dict(Counter(r['module'] for r in exposed)),
                 'complex_rows': sum(features(r['source'])['complex'] for r in exposed),
                 'use': 'EXPOSED_REGRESSION_ONLY_NOT_NEW_INDEPENDENT_EVIDENCE'}
    overlap = {}
    for field, transform in [('segment_id', lambda r:r['segment_id']),
                             ('group_id', lambda r:r.get('leakage_group_id', r.get('group_id'))),
                             ('normalized_source', lambda r:normalized(r['source']))]:
        overlap[field] = len({transform(r) for r in train} & {transform(r) for r in exposed})
    assert not any(overlap.values())

    blind = ROOT / 'reports/independent-test300-20260927/blind-review-60.csv'
    sources.append(blind)
    with blind.open(encoding='utf-8-sig', newline='') as stream:
        blind_rows = list(csv.DictReader(stream))
    assert len(blind_rows) == 60
    triage = []
    for row in blind_rows:
        checks = {letter: findings(row['原文'], row['译文'+letter]) for letter in 'ABCDE'}
        triage.append({'segment_id': row['segment_id'], 'source': row['原文'],
                       'candidate_checks': checks, 'human_preference': '', 'human_notes': '',
                       'semantic_model_review': 'NOT_RUN', 'human_review': 'NOT_RUN'})
    save('blind60-structural-triage.json', triage)
    with (REPORT / 'blind60-structural-triage.csv').open('x', encoding='utf-8-sig', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['segment_id', '原文', 'A规则待审', 'B规则待审', 'C规则待审', 'D规则待审', 'E规则待审', '人工偏好', '人工备注'])
        for row in triage:
            writer.writerow([row['segment_id'], row['source'],
                             *[','.join(row['candidate_checks'][c]['syntax_review_flags']) for c in 'ABCDE'], '', ''])
    save('summary.json', {'utc': utc(), 'status': 'BATCH_DIAGNOSIS_COMPLETE_NOT_SEMANTIC_GOLD',
        'training_profiles': summaries, 'GRPO_candidate_audit': rollout_summary,
        'test_source_profile': test_info, 'train_vs_exposed_test_overlap': overlap,
        'blind60_rule_flagged_rows': sum(any(c['syntax_review_flags'] for c in r['candidate_checks'].values()) for r in triage),
        'human_review': 'NOT_RUN', 'reference_rewrites': 0, 'challenge_text_access': False,
        'limitations': ['Syntax checks do not establish semantic correctness or source revision equality.',
            'Positive advantage alongside a format flag is a reward blind spot candidate, not proof of causal damage.',
            'All three GRPO branches share a SFT parent; exposed test is diagnosis/regression only.'],
        'sources': [{'path': str(p), 'sha256': sha(p)} for p in sources]})
    print((REPORT / 'summary.json').read_text())


if __name__ == '__main__':
    main()
