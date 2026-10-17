"""Whole-text challenge scoring and paired group/repeat reporting; no selection."""
import os
os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', TOKENIZERS_PARALLELISM='false')
import argparse
import csv
import math
import numpy as np
from importlib import metadata
from challenge100_support_20261012 import *
from corpus_rules import syntax_flags

CELLS = ['base', 'sft', 'seed44'] + [f'DS_{i:02}' for i in range(1, 11)]

def load_all():
    check_frozen()
    population = rows(RUN / 'inputs/scoring_rows.jsonl')
    prompts = rows(RUN / 'inputs/prompts.jsonl')
    assert len(population) == len(prompts) == 100
    assert [(r['segment_id'], r['group_id'], r['source']) for r in population] == [(r['segment_id'], r['group_id'], r['source']) for r in prompts]
    outputs = {}
    for cell in CELLS:
        verify(read(RUN / f'outputs/{cell}.complete.json')['files'])
        outputs[cell] = rows(RUN / f'outputs/{cell}.jsonl')
        assert len(outputs[cell]) == 100
        assert [(r['segment_id'], r['group_id']) for r in outputs[cell]] == [(r['segment_id'], r['group_id']) for r in population]
        assert all(r['system'] == cell and r['status'] == 'ok' for r in outputs[cell])
    return population, outputs

def score():
    population, outputs = load_all()
    save(QUEUE / 'analysis-code-freeze.json', {'utc': utc(), 'before_challenge_quality_scores': not list(REPORT.glob('*.scores.jsonl')),
        'files': [item(Path(__file__)), item(ROOT / 'scripts/analyze_sft_ablation.py'), item(ROOT / 'scripts/grpo_reward_worker.py')]}, exclusive=True)
    from grpo_reward_worker import Scorer
    scorer = Scorer('mps')
    historical = read(ROOT / 'reports/strong-sft-grpo-low-lr-20260924/comparison.local.json')[:2]
    probe = scorer.scores([{'src': r['source'], 'ref': r['reference'], 'mt': r['G']} for r in historical])
    gate = {'utc': utc(), 'actual': probe, 'expected': [r['G_COMET'] for r in historical],
        'max_abs_difference': max(abs(v - r['G_COMET']) for v, r in zip(probe, historical)), 'tolerance': 1e-5}
    save(REPORT / 'comet-historical-reproduction.json', gate, exclusive=True)
    assert gate['max_abs_difference'] <= 1e-5
    samples = {cell: [{'src': r['source'], 'ref': r['reference'], 'mt': o['raw_text'].strip()} for r, o in zip(population, out)] for cell, out in outputs.items()}
    lengths = {cell: [scorer.lengths(s) for s in ss] for cell, ss in samples.items()}
    overflows = {cell: [{'segment_id': population[i]['segment_id'], 'lengths': ns} for i, ns in enumerate(values) if max(ns.values()) > scorer.input_limit] for cell, values in lengths.items()}
    save(REPORT / 'full-text-capacity.json', {'utc': utc(), 'actual_input_limit_including_special_tokens': scorer.input_limit,
        'encoder_max_positions': scorer.model.encoder.max_positions, 'lengths': lengths, 'overflows': overflows,
        'truncated': 0, 'excluded': 0, 'population_per_system': 100}, exclusive=True)
    total_valid = 0
    for cell in CELLS:
        destination = REPORT / f'{cell}.scores.jsonl'
        assert not destination.exists(), 'Do not overwrite score attempts'
        if overflows[cell]:
            values = [None] * 100
            status = 'FULL_SYSTEM_COMET_UNAVAILABLE_OVER_CAPACITY'
            event('comet_unavailable', cell=cell, overflows=overflows[cell], no_exclusion=True)
        else:
            values = []
            for offset in range(0, 100, 20):
                values += scorer.scores(samples[cell][offset:offset + 20])
                event('comet_progress', cell=cell, completed=len(values), total=100)
            assert len(values) == 100 and all(math.isfinite(x) for x in values)
            total_valid += 100; status = 'PASS_FULL100'
        for row, value, ns in zip(population, values, lengths[cell]):
            append(destination, {'segment_id': row['segment_id'], 'system': cell, 'COMET': value, 'token_lengths': ns})
        save(REPORT / f'{cell}.scores.complete.json', {'status': status, 'utc': utc(), 'records': 100, 'files': [item(destination)],
            'translation_file': item(RUN / f'outputs/{cell}.jsonl'), 'full_text': True, 'excluded': 0}, exclusive=True)
    check_frozen()
    save(REPORT / 'scoring-complete.json', {'status': 'FULL_TEXT_SCORING_RECORDED', 'utc': utc(), 'valid_scores': total_valid,
        'systems': 13, 'triples': 1300, 'files': [item(REPORT / f'{c}.scores.jsonl') for c in CELLS],
        'unavailable_systems': [c for c in CELLS if overflows[c]], 'truncated': 0, 'excluded': 0}, exclusive=True)

def safe_csv(value):
    s = str(value)
    return "'" + s if s.startswith(('=', '+', '-', '@')) else s

def analyze():
    population, outputs = load_all()
    verify(read(QUEUE / 'analysis-code-freeze.json')['files'])
    verify(read(REPORT / 'scoring-complete.json')['files'])
    texts = {c: [r['raw_text'].strip() for r in outputs[c]] for c in CELLS}
    scores = {c: rows(REPORT / f'{c}.scores.jsonl') for c in CELLS}
    comet = {}
    for c, rs in scores.items():
        assert len(rs) == 100 and [r['segment_id'] for r in rs] == [r['segment_id'] for r in population]
        if all(r['COMET'] is not None for r in rs): comet[c] = np.array([r['COMET'] for r in rs])
        else: assert all(r['COMET'] is None for r in rs)
    from analyze_sft_ablation import paired_metrics
    aggregate, boot, signatures, groups, lexical = paired_metrics(texts, comet, population)
    ds = [f'DS_{i:02}' for i in range(1, 11)]
    repeat_draws = np.random.default_rng(20261012).integers(0, 10, size=(2000, 10))
    comparisons, spread = {}, {}
    for metric in ('COMET', 'BLEU', 'chrF'):
        values = aggregate[metric]
        for c in CELLS: values.setdefault(c, None)
        comparable = all(values[c] is not None for c in ds)
        means = [values[c] for c in ds] if comparable else []
        spread[metric] = {'mean': float(np.mean(means)) if means else None,
            'sample_std': float(np.std(means, ddof=1)) if means else None,
            'min': float(min(means)) if means else None, 'max': float(max(means)) if means else None,
            'complete_repeats': 10 if means else 0}
        contrasts = {}
        if comparable:
            matrix = np.stack([boot[metric][c] for c in ds])
            resampled = matrix[repeat_draws, np.arange(2000)[:, None]].mean(axis=1)
        for reference in ('base', 'sft', 'DeepSeek_mean'):
            left = values['seed44']
            right = spread[metric]['mean'] if reference == 'DeepSeek_mean' else values[reference]
            if left is None or right is None:
                contrasts[reference] = {'delta': None, 'ci95': None, 'reason': 'Whole-system COMET unavailable; no partial mean'}
            else:
                baseline = resampled if reference == 'DeepSeek_mean' else boot[metric][reference]
                contrasts[reference] = {'delta': left - right, 'ci95': [float(x) for x in np.quantile(boot[metric]['seed44'] - baseline, [.025, .975])]}
        comparisons[metric] = contrasts
    diagnostics = {}
    for c in CELLS:
        flags = [syntax_flags(row['source'], value) for row, value in zip(population, texts[c])]
        diagnostics[c] = {'records': 100, 'caps': sum(x['stop_reason'] in ('length', 'max_tokens') for x in outputs[c]),
            'empty': sum(not t for t in texts[c]), 'format_review_candidates': sum(bool(x) for x in flags),
            'label': 'Rule flags are review candidates, not confirmed errors or human pass rates'}
    combined = []
    for i, row in enumerate(population):
        combined.append({**row, 'translations': {c: texts[c][i] for c in CELLS},
            'COMET': {c: scores[c][i]['COMET'] for c in CELLS},
            'chrF': {c: lexical['chrF'].sentence_score(texts[c][i], [row['reference']]).score for c in CELLS},
            'stop_reasons': {c: outputs[c][i]['stop_reason'] for c in CELLS},
            'format_review_flags': {c: syntax_flags(row['source'], texts[c][i]) for c in CELLS},
            'human_preference': '', 'human_evaluation': ''})
    summary = {'status': 'COMPUTED_PENDING_INDEPENDENT_AUDIT', 'utc': utc(), 'population': 'Originally sealed deliberately difficult challenge100',
        'records': 100, 'groups': groups, 'systems': CELLS, 'metrics': aggregate, 'DeepSeek_ten_repeat_spread': spread,
        'seed44_minus_comparators': comparisons, 'diagnostics': diagnostics, 'signatures': signatures,
        'inference_updates': 0, 'checkpoint_reselection': False, 'training_stays_stopped': True,
        'challenge_exposed_after_this_evaluation': True, 'human_review': 'NOT_RUN',
        'limitations': ['100 unique sources in40 leakage groups, not1300 independent sources',
            'Deliberately difficult set; not a random production sample', 'Project references retained, not certified human gold',
            'Bootstrap is descriptive and conditional on this fixed chosen checkpoint', 'Cannot establish stable superiority across training seeds or all game text',
            'Unused early draft contains3 overlaps; actual selected-model training ancestry and all other prepared canonical training sets have zero overlaps'],
        'api_run': read(RUN / 'outputs/api-complete.json')}
    save(REPORT / 'summary.json', summary, exclusive=True)
    save(REPORT / 'comparison.local.json', combined, exclusive=True)
    with (REPORT / 'challenge100-review.csv').open('x', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['序号', 'segment_id', '原文', '项目参考', '原版', '纯SFT', 'Seed44', 'DeepSeek第1轮', 'Seed44 COMET', 'DeepSeek十轮COMET均值', '人工偏好', '人工评价'])
        for r in combined:
            dv = [r['COMET'][c] for c in ds]
            writer.writerow([safe_csv(x) for x in [r['index'], r['segment_id'], r['source'], r['reference'], r['translations']['base'],
                r['translations']['sft'], r['translations']['seed44'], r['translations']['DS_01'], r['COMET']['seed44'],
                float(np.mean(dv)) if all(x is not None for x in dv) else '', '', '']])
    with (REPORT / 'all-systems-summary.csv').open('x', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f); writer.writerow(['系统', 'COMET', 'BLEU', 'chrF', '到达输出上限', '空输出'])
        for c in CELLS: writer.writerow([c, *[aggregate[m][c] for m in ('COMET', 'BLEU', 'chrF')], diagnostics[c]['caps'], diagnostics[c]['empty']])
        writer.writerow(['DeepSeek十轮均值', *[spread[m]['mean'] for m in ('COMET', 'BLEU', 'chrF')], '', ''])
    np.savez_compressed(REPORT / 'bootstrap.npz', **{m + '__' + c: v for m, arms in boot.items() for c, v in arms.items()}, repeat_draws=repeat_draws)
    save(REPORT / 'analysis-manifest.json', {'utc': utc(), 'status': 'COMPUTED', 'files': [item(REPORT / n) for n in ('summary.json', 'comparison.local.json', 'challenge100-review.csv', 'all-systems-summary.csv', 'bootstrap.npz')],
        'versions': {k: metadata.version(k) for k in ('torch', 'numpy', 'sacrebleu', 'unbabel-comet', 'transformers')}}, exclusive=True)
    event('challenge_analysis_complete', seed44={m: aggregate[m]['seed44'] for m in ('COMET', 'BLEU', 'chrF')}, DeepSeek_mean={m: spread[m]['mean'] for m in spread})

if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('phase', choices=['score', 'analyze']); args = parser.parse_args()
    try: globals()[args.phase]()
    except BaseException:
        failure('analysis-' + args.phase)
        raise
