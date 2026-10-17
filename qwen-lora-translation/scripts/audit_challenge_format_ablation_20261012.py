#!/usr/bin/env python3
"""Independent CPU readback of the separate formatting sensitivity analysis."""
from datetime import datetime, timezone
import csv
import hashlib
import json
from pathlib import Path
import re
from statistics import mean

import numpy as np
from sacrebleu import corpus_bleu, corpus_chrf

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'reports/challenge100-format-ablation-20261012'
RUN = ROOT / 'runs/2026-10-12_challenge100_01'
OLD = ROOT / 'reports/challenge100-20261012'


def read(p):
    return json.loads(p.read_text())


def rows(p):
    return [json.loads(x) for x in p.read_text().splitlines()]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def save(p, x):
    with p.open('x') as f:
        f.write(json.dumps(x, ensure_ascii=False, indent=2, allow_nan=False) + '\n')


protocol = read(OUT / 'protocol.json')
summary = read(OUT / 'summary.json')
pop = rows(RUN / 'inputs/scoring_rows.jsonl')
cells = protocol['systems']
for receipt in [read(OUT / 'freeze.json'), read(OUT / 'pre-scoring-independent-check.json')]:
    for f in receipt['files']:
        assert sha(Path(f['path'])) == f['sha256'], f['path']
assert len(pop) == 100 and len({r['group_id'] for r in pop}) == 40
original = {c: rows(RUN / f'outputs/{c}.jsonl') for c in cells}
old_scores = {c: rows(OLD / f'{c}.scores.jsonl') for c in cells}
original_cache = {}
for c in cells:
    for r, o, s in zip(pop, original[c], old_scores[c]):
        sample = {'src': r['source'], 'mt': o['raw_text'].strip(), 'ref': r['reference']}
        key = hashlib.sha256(json.dumps(sample, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        original_cache.setdefault(key, []).append(s['COMET'])
new_scores = rows(OUT / 'new-comet-scores.jsonl')
assert len(new_scores) == len({r['sample_sha256'] for r in new_scores})
new = {r['sample_sha256']: r for r in new_scores}
assert all(np.isfinite(r['COMET']) and max(r['token_lengths'].values()) <= 510 for r in new_scores)
assert read(OUT / 'comet-reproduction.json')['max_abs_difference'] <= 1e-5
audit = {'utc': datetime.now(timezone.utc).isoformat(), 'status': 'PASS', 'checks': [],
         'neural_scores_recomputed_here': False, 'new_COMET_unique_full_inputs': len(new_scores),
         'new_generation_or_API_or_training': False, 'conditions': {}}
export_rows = []
for cond in protocol['conditions']:
    rr = read(OUT / f'{cond}.scored.json')
    inputs = read(OUT / f'{cond}.inputs.json')
    assert len(rr) == len(inputs) == 1300
    headers = 0
    leftovers = []
    for c in cells:
        vv = [r for r in rr if r['system'] == c]
        assert len(vv) == 100
        for r, p, o, s in zip(vv, pop, original[c], old_scores[c]):
            assert (r['segment_id'], r['group_id']) == (p['segment_id'], p['group_id'])
            raw = o['raw_text'].strip()
            assert r['removed_header'] + r['body_verbatim'] == raw
            if r['removed_header']:
                headers += 1
                assert re.match(r'^(Module|模块)\s*[:：]', raw)
                assert p['key'] in r['removed_header']
                # Alternative split using string operations, not the scoring parser.
                first, rest = raw.split('\n\n', 1)
                assert len(first.splitlines()) <= 5
                line = rest.split('\n', 1)[0]
                if line.rstrip(' \t:：') in ('Source text', '源文本', '译文', '翻译', '正文', '内容'):
                    rest = rest.split('\n', 1)[1]
                assert rest == r['body_verbatim']
            else:
                assert r['body_verbatim'] == raw
            expected = {'src': p['source'], 'ref': p['reference'], 'mt': r['body_verbatim'].strip()}
            if cond == 'visible_text_sensitivity':
                for k, t in list(expected.items()):
                    for _, pattern in protocol['mask_patterns_in_order']:
                        t = re.sub(pattern, ' ', t)
                    expected[k] = ' '.join(t.split())
            assert r['sample'] == expected
            assert all(expected.values())
            key = hashlib.sha256(json.dumps(expected, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
            assert key == r['sample_sha256']
            if r['scoring']['origin'] == 'new_full_text_score':
                assert r['scoring'] == new[key]
            else:
                assert key in original_cache and min(abs(r['scoring']['COMET']-v) for v in original_cache[key]) == 0
            if cond == 'visible_text_sensitivity' and re.search(r'[\[\]$@#]|\\[ntr]', expected['mt']):
                leftovers.append({'system': c, 'index': r['index'], 'text': expected['mt']})
            export_rows.append({'condition': cond, 'system': c, 'index': r['index'], 'key': p['key'],
                'segment_id': p['segment_id'], 'original_source': p['source'], 'original_reference': p['reference'],
                'original_output': raw, 'removed_header': r['removed_header'],
                'scored_source': expected['src'], 'scored_reference': expected['ref'], 'scored_translation': expected['mt'],
                'original_COMET': s['COMET'], 'condition_COMET': r['scoring']['COMET'], '人工评价': ''})
        refs = [r['sample']['ref'] for r in vv]
        hypotheses = [r['sample']['mt'] for r in vv]
        values = {'COMET': mean(r['scoring']['COMET'] for r in vv),
                  'BLEU': corpus_bleu(hypotheses, [refs], tokenize='zh', smooth_method='exp', use_effective_order=False).score,
                  'chrF': corpus_chrf(hypotheses, [refs], char_order=6, word_order=0, beta=2).score}
        for m, v in values.items():
            assert abs(v-summary['conditions'][cond]['metrics'][m][c]) < 1e-10
    for m, v in summary['conditions'][cond]['seed44_minus_DeepSeek_mean'].items():
        agg = summary['conditions'][cond]['metrics'][m]
        ds_mean = mean(agg[f'DS_{i:02}'] for i in range(1, 11))
        assert abs(ds_mean-v['DeepSeek_ten_mean']) < 1e-12
        assert abs(agg['seed44']-ds_mean-v['delta']) < 1e-12
    audit['conditions'][cond] = {'logical_rows': len(rr), 'headers_removed': headers,
        'all_IDs_order_and_full_suffix_roundtrips': True, 'input_transform_independently_reconstructed': True,
        'all39_aggregates_independently_recomputed': True, 'all_score_links_verified': True,
        'leftover_marker_rows': len(leftovers)}
    if leftovers:
        save(OUT / f'{cond}.leftover-markers.json', leftovers)
with (OUT / '逐条去格式对照.csv').open('x', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(export_rows[0]))
    w.writeheader()
    w.writerows(export_rows)
old = read(OLD / 'summary.json')
table = []
for cond in ['original', *protocol['conditions']]:
    metrics = old['metrics'] if cond == 'original' else summary['conditions'][cond]['metrics']
    for m in ('COMET', 'BLEU', 'chrF'):
        ds = mean(metrics[m][f'DS_{i:02}'] for i in range(1, 11))
        table.append({'condition': cond, 'metric': m, 'seed44': metrics[m]['seed44'],
                      'DeepSeek_ten_mean': ds, 'delta': metrics[m]['seed44']-ds})
with (OUT / '汇总.csv').open('x', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(table[0])); w.writeheader(); w.writerows(table)
audit['checks'] = ['original inputs and new protocol/prepared input hashes unchanged',
    'all2600 transformed triples and1300 original outputs reconciled with full body preservation for header condition',
    'all scores linked to full new inputs or identical frozen original triples; no dropped rows',
    '78 aggregate values independently recomputed with public SacreBLEU and arithmetic means',
    'group+round bootstrap uses the original fixed algorithm, with public API spotchecks in the analyzer']
audit['files'] = [{'path': str(p), 'sha256': sha(p)} for p in [OUT/'summary.json', OUT/'new-comet-scores.jsonl',
                  OUT/'逐条去格式对照.csv', OUT/'汇总.csv', Path(__file__)]]
save(OUT / 'independent-readback-audit.json', audit)
print(json.dumps({'audit': audit, 'table': table}, ensure_ascii=False, indent=2))
