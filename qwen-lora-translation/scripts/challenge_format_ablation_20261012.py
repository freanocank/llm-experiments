#!/usr/bin/env python3
"""Separate post-hoc formatting sensitivity analysis; no model generation or updates."""
import argparse
from datetime import datetime, timezone
import hashlib
from importlib import metadata
import json
import os
from pathlib import Path
import re
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / 'runs/2026-10-12_challenge100_01'
OLD = ROOT / 'reports/challenge100-20261012'
OUT = ROOT / 'reports/challenge100-format-ablation-20261012'
CELLS = ['base', 'sft', 'seed44'] + [f'DS_{i:02}' for i in range(1, 11)]
CONDITIONS = ['header_only', 'visible_text_sensitivity']


def read(p):
    return json.loads(p.read_text())


def rows(p):
    return [json.loads(x) for x in p.read_text().splitlines()]


def digest(t):
    return hashlib.sha256(t.encode('utf-8')).hexdigest()


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def save(p, x):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('x') as f:
        f.write(json.dumps(x, ensure_ascii=False, indent=2, allow_nan=False) + '\n')


def utc():
    return datetime.now(timezone.utc).isoformat()


def verify(items):
    for x in items:
        p = Path(x['path'])
        if not p.is_absolute():
            p = ROOT / p
        assert sha(p) == x['sha256'], str(p)


def header_body(t, key):
    """Remove an anchored metadata block and one optional output label; never edit body."""
    t = t.strip()
    if not re.match(r'^(?:Module|模块)\s*[:：]', t):
        return '', t
    sep = re.search(r'\n[ \t]*\n', t)
    assert sep is not None, 'Unrecognized header separator'
    head, remaining = t[:sep.end()], t[sep.end():]
    assert key in head and len(head.splitlines()) <= 6, 'Unknown metadata block'
    label = re.match(r'^(?:Source text|源文本|译文|翻译|正文|内容)\s*[:：][ \t]*\n', remaining)
    if label:
        head += remaining[:label.end()]
        remaining = remaining[label.end():]
    # Keep full body including untranslated English and broken code fields.
    assert remaining.strip(), 'Empty extracted translation'
    assert head + remaining == t
    return head, remaining


PATTERNS = [
    ('bracket', r'\[[^\[\]]*\]'),
    ('reference', r'\$[^$\r\n]+\$'),
    ('icon', r'@[^@!\s]+!'),
    ('style', r'#!|#[A-Za-z_][A-Za-z_0-9]*(?:;[A-Za-z_][A-Za-z_0-9]*)*'),
    ('escaped_whitespace', r'\\[ntr]'),
]


def visible(t):
    changes = []
    for name, pattern in PATTERNS:
        found = list(re.finditer(pattern, t))
        changes.append({'kind': name, 'removed': [m[0] for m in found]})
        t = re.sub(pattern, ' ', t)
    return re.sub(r'\s+', ' ', t).strip(), changes


def load():
    verify(read(OUT / 'freeze.json')['files'])
    pop = rows(RUN / 'inputs/scoring_rows.jsonl')
    return pop, {c: rows(RUN / f'outputs/{c}.jsonl') for c in CELLS}


def prepare():
    assert not OUT.exists(), 'Use a new version instead of overwriting'
    pop = rows(RUN / 'inputs/scoring_rows.jsonl')
    assert len(pop) == 100 and len({r['segment_id'] for r in pop}) == 100
    files = [RUN / 'inputs/scoring_rows.jsonl', RUN / 'inputs/prompts.jsonl',
             OLD / 'summary.json', ROOT / 'scripts/grpo_reward_worker.py',
             ROOT / 'scripts/grpo_rewards.py', ROOT / 'scripts/sft_support.py',
             ROOT / 'scripts/analyze_sft_ablation.py', Path(__file__)]
    prepared = {x: [] for x in CONDITIONS}
    counts = {}
    for c in CELLS:
        verify(read(RUN / f'outputs/{c}.complete.json')['files'])
        rr = rows(RUN / f'outputs/{c}.jsonl')
        ss = rows(OLD / f'{c}.scores.jsonl')
        assert len(rr) == len(ss) == 100
        files += [RUN / f'outputs/{c}.jsonl', OLD / f'{c}.scores.jsonl']
        counts[c] = 0
        for i, (r, o, s) in enumerate(zip(pop, rr, ss)):
            assert r['segment_id'] == o['segment_id'] == s['segment_id']
            assert o['system'] == c and o['status'] == 'ok'
            assert o['group_id'] == r['group_id']
            raw = o['raw_text'].strip()
            head, body = header_body(raw, r['key'])
            counts[c] += bool(head)
            for cond in CONDITIONS:
                src, ref, mt = r['source'], r['reference'], body.strip()
                edits = {}
                if cond == 'visible_text_sensitivity':
                    src, edits['src'] = visible(src)
                    ref, edits['ref'] = visible(ref)
                    mt, edits['mt'] = visible(mt)
                assert src and ref and mt, f'Empty text: {cond}/{c}/{i+1}'
                sample = {'src': src, 'mt': mt, 'ref': ref}
                prepared[cond].append({'condition': cond, 'system': c,
                    'segment_id': r['segment_id'], 'group_id': r['group_id'], 'index': i+1,
                    'removed_header': head, 'body_verbatim': body, 'sample': sample,
                    'mask_edits': edits,
                    'sample_sha256': digest(json.dumps(sample, ensure_ascii=False, sort_keys=True)),
                    'unchanged_original_input': sample == {'src': r['source'], 'mt': raw, 'ref': r['reference']},
                    'original_COMET': s['COMET']})
    protocol = {'utc': utc(), 'status': 'PREREGISTERED_BEFORE_NEW_SCORES',
        'question': 'Does the challenge100 score advantage persist after deterministic output/header or code removal?',
        'scope': 'Post-hoc sensitivity on the same already exposed 100 rows; not an independent confirmation or pure semantic LQE.',
        'records_per_cell': 100, 'groups': 40, 'systems': CELLS,
        'conditions': {
            'header_only': 'Anchored Module/模块 metadata through first blank line; optional Source text/源文本/译文/翻译/正文/内容 label. Preserve complete suffix byte-for-byte. No correction of English copies or broken placeholders.',
            'visible_text_sensitivity': 'First apply header_only, then the same listed patterns to source, reference and every hypothesis, replacing each match by a space and collapsing whitespace. No lexical rewriting or number/punctuation removal.'},
        'mask_patterns_in_order': PATTERNS,
        'limits': ['Removing dynamic fields also removes semantic role and entity information, so visible_text_sensitivity is not a pure semantic score.',
                   'Malformed unmatched tags not matching the fixed patterns remain; no results-driven cleanup.',
                   'No row is dropped; untranslated English remains.',
                   'Different conditions change the metric input distribution; compare systems within a condition.',
                   'Group/round bootstrap intervals are descriptive, unadjusted and from exposed challenge data.'],
        'scoring': {'COMET': 'same frozen wmt22-comet-da checkpoint, existing MPS scorer, full input capacity checks; unchanged exact triples use original score cache',
                    'BLEU': 'SacreBLEU zh, exp, effective_order=False', 'chrF': 'char_order=6 word_order=0 beta=2',
                    'DS_summary': 'Mean of 10 complete corpus scores, never select the best output per item'},
        'no_API': True, 'no_training_or_new_generation': True, 'header_counts': counts}
    save(OUT / 'protocol.json', protocol)
    save(OUT / 'freeze.json', {'utc': utc(), 'files': [{'path': str(p), 'sha256': sha(p)} for p in files]})
    for cond in CONDITIONS:
        save(OUT / f'{cond}.inputs.json', prepared[cond])
    save(OUT / 'preparation.json', {'utc': utc(), 'header_counts': counts,
        'conditions': {c: {'records': len(v), 'unchanged': sum(r['unchanged_original_input'] for r in v),
                          'unique_input_triples': len({r['sample_sha256'] for r in v})} for c, v in prepared.items()}})
    print(json.dumps(read(OUT / 'preparation.json'), ensure_ascii=False), flush=True)


def score():
    load()
    assert not (OUT / 'new-comet-scores.jsonl').exists(), 'No restarting an existing attempt'
    from grpo_reward_worker import Scorer
    start = time.monotonic()
    scorer = Scorer('mps')
    # Historical score reproduction with the same 4-wide batch.
    pop = rows(RUN / 'inputs/scoring_rows.jsonl')
    old = rows(RUN / 'outputs/seed44.jsonl')[:4]
    ss = rows(OLD / 'seed44.scores.jsonl')[:4]
    probe = scorer.scores([{'src': r['source'], 'ref': r['reference'], 'mt': o['raw_text'].strip()}
                           for r, o in zip(pop, old)])
    diff = max(abs(x-y['COMET']) for x, y in zip(probe, ss))
    assert diff <= 1e-5, diff
    save(OUT / 'comet-reproduction.json', {'utc': utc(), 'actual': probe, 'original': [s['COMET'] for s in ss],
                                         'max_abs_difference': diff, 'tolerance': 1e-5, 'input_limit': scorer.input_limit})
    cache = {}
    all_inputs = {cond: read(OUT / f'{cond}.inputs.json') for cond in CONDITIONS}
    for vv in all_inputs.values():
        for r in vv:
            if r['unchanged_original_input']:
                cache[r['sample_sha256']] = {'COMET': r['original_COMET'], 'origin': 'original_exact_input_cache'}
    novel = {}
    for vv in all_inputs.values():
        for r in vv:
            if r['sample_sha256'] not in cache:
                novel.setdefault(r['sample_sha256'], r['sample'])
    save(OUT / 'scoring-started.json', {'utc': utc(), 'pid': os.getpid(), 'new_unique_triples': len(novel),
        'logical_rows': 2600, 'cache_unique_triples': len(cache)})
    print(f'COMET ready; {len(novel)} new unique triples', flush=True)
    keys = list(novel)
    with (OUT / 'new-comet-scores.jsonl').open('x') as f:
        for offset in range(0, len(keys), 20):
            kk = keys[offset:offset+20]
            samples = [novel[k] for k in kk]
            lengths = [scorer.lengths(s) for s in samples]
            scores = scorer.scores(samples)
            for key, value, size in zip(kk, scores, lengths):
                record = {'sample_sha256': key, 'COMET': value, 'token_lengths': size,
                          'origin': 'new_full_text_score'}
                cache[key] = record
                f.write(json.dumps(record, allow_nan=False) + '\n')
            f.flush()
            print(f'COMET {offset+len(kk)}/{len(keys)}; elapsed {time.monotonic()-start:.1f}s', flush=True)
    for cond, vv in all_inputs.items():
        save(OUT / f'{cond}.scored.json', [{**r, 'scoring': cache[r['sample_sha256']]} for r in vv])
    verify(read(OUT / 'freeze.json')['files'])
    save(OUT / 'scoring-complete.json', {'utc': utc(), 'new_unique_triples': len(novel),
        'total_logical_rows': 2600, 'seconds': time.monotonic()-start, 'historical_probe_max_abs_difference': diff,
        'no_truncation': True, 'no_omitted_rows': True,
        'packages': {p: metadata.version(p) for p in ('unbabel-comet', 'torch', 'sacrebleu', 'numpy')}})


def analyze():
    from analyze_sft_ablation import paired_metrics
    pop, _ = load()
    assert (OUT / 'scoring-complete.json').exists()
    result = {'utc': utc(), 'status': 'COMPUTED_PENDING_INDEPENDENT_AUDIT',
              'records': 100, 'groups': 40, 'conditions': {}}
    for cond in CONDITIONS:
        vv = read(OUT / f'{cond}.scored.json')
        grouped = {c: [r for r in vv if r['system'] == c] for c in CELLS}
        for c, rr in grouped.items():
            assert len(rr) == 100 and [r['segment_id'] for r in rr] == [r['segment_id'] for r in pop]
        used_pop = [{**r, 'source': v['sample']['src'], 'reference': v['sample']['ref']}
                    for r, v in zip(pop, grouped['seed44'])]
        for c in CELLS:
            assert [(r['sample']['src'], r['sample']['ref']) for r in grouped[c]] == [(r['source'], r['reference']) for r in used_pop]
        texts = {c: [r['sample']['mt'] for r in grouped[c]] for c in CELLS}
        comet = {c: np.array([r['scoring']['COMET'] for r in grouped[c]]) for c in CELLS}
        agg, boot, sig, groups, _ = paired_metrics(texts, comet, used_pop)
        ds = [f'DS_{i:02}' for i in range(1, 11)]
        repeat_draws = np.random.default_rng(20261012).integers(0, 10, size=(2000, 10))
        comparisons = {}
        for m in agg:
            scores = [agg[m][c] for c in ds]
            matrix = np.stack([boot[m][c] for c in ds])
            sampled = matrix[repeat_draws, np.arange(2000)[:, None]].mean(axis=1)
            differences = boot[m]['seed44'] - sampled
            comparisons[m] = {'seed44': agg[m]['seed44'], 'DeepSeek_ten_mean': float(np.mean(scores)),
                'delta': agg[m]['seed44']-float(np.mean(scores)),
                'ci95_descriptive_group_and_round_bootstrap': np.quantile(differences, [.025, .975]).tolist(),
                'DS_round_min': min(scores), 'DS_round_max': max(scores)}
        result['conditions'][cond] = {'metrics': agg, 'seed44_minus_DeepSeek_mean': comparisons,
            'lexical_signatures': sig, 'groups': groups}
        print(cond, json.dumps(comparisons, ensure_ascii=False), flush=True)
    save(OUT / 'summary.json', result)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('op', choices=['prepare', 'score', 'analyze'])
    args = p.parse_args()
    {'prepare': prepare, 'score': score, 'analyze': analyze}[args.op]()
