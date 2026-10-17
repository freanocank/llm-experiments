#!/usr/bin/env python3
"""Score completed parameter trials and compare all held-out validation rows."""
import argparse
from datetime import datetime, timezone
from importlib import metadata
import json
from pathlib import Path
import shutil

import numpy as np
from sacrebleu.metrics import BLEU, CHRF

from grpo_client import RewardClient
from sft_support import read_jsonl, sha, write_json


def verify_run(root, path):
    manifest = json.loads((path/'run-manifest.json').read_text())
    if manifest['status'] != 'complete':
        raise ValueError('Run is incomplete: ' + str(path))
    for item in manifest['inputs'] + manifest['outputs']:
        if sha(root.parent/item['path']) != item['sha256']:
            raise ValueError('Run artifact changed: ' + item['path'])
    result = json.loads((path/'outputs/result.json').read_text())
    return manifest, result


def paired_metrics(texts, comet, rows):
    refs = [r['reference'] for r in rows]
    group_ids = sorted({r['group_id'] for r in rows})
    groups = [[i for i, r in enumerate(rows) if r['group_id'] == g] for g in group_ids]
    draws = np.random.default_rng(42).integers(0, len(groups), size=(2000, len(groups)))
    counts = np.array([np.bincount(draw, minlength=len(groups)) for draw in draws])
    denom = counts @ np.array([len(g) for g in groups])
    aggregate = {'COMET': {k: float(v.mean()) for k, v in comet.items()}}
    boot = {'COMET': {k: (counts @ np.array([v[g].sum() for g in groups]))/denom for k, v in comet.items()}}
    metrics = {'BLEU': BLEU(tokenize='zh', smooth_method='exp', effective_order=False),
               'chrF': CHRF(char_order=6, word_order=0, beta=2)}
    signatures = {}
    for name, metric in metrics.items():
        aggregate[name], boot[name] = {}, {}
        for arm, values in texts.items():
            aggregate[name][arm] = metric.corpus_score(values, [refs]).score
            stats = np.array(metric._extract_corpus_statistics(values, [refs]), dtype=np.int64)
            grouped = np.array([stats[g].sum(axis=0) for g in groups])
            boot[name][arm] = np.array([metric._aggregate_and_compute([x.tolist()]).score for x in counts @ grouped])
            for iteration in (0, 17, 1999):
                ids = [i for g in draws[iteration] for i in groups[g]]
                check = metric.corpus_score([values[i] for i in ids], [[refs[i] for i in ids]]).score
                if abs(check-boot[name][arm][iteration]) > 1e-10:
                    raise ValueError('Bootstrap differs from public SacreBLEU API')
        signatures[name] = str(metric.get_signature())
    return aggregate, boot, signatures, len(groups), metrics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runs', type=Path, nargs='+', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    if (output/'analysis-started.json').exists() or (output/'summary.json').exists():
        raise ValueError('Use a new report version instead of overwriting an analysis attempt')
    original = json.loads((root/'reports/validation-2026-09-22-v2/comparison.local.json').read_text())
    old_summary = json.loads((root/'reports/validation-2026-09-22-v2/summary.json').read_text())
    canonical = read_jsonl(root/'data/prepared/ek2-real-v0.1/canonical/valid.jsonl')
    if len(original) != 200 or len(canonical) != 200:
        raise ValueError('Unexpected validation size')
    for old, row in zip(original, canonical):
        if (old['segment_id'], old['source'], old['reference'], old['group_id']) != (row['segment_id'], row['source'], row['target'], row['leakage_group_id']):
            raise ValueError('Validation identity/source/reference/group mismatch')
    reference_run = root/'runs/2026-09-22_sft_01'
    _, reference_result = verify_run(root, reference_run)
    reference_order = json.loads((reference_run/'inputs/training_order.json').read_text())['ids']
    reference_steps = read_jsonl(reference_run/'logs/train_steps.jsonl')
    train_tokens = sum(r['supervised_tokens'] for r in reference_steps)
    results = {'reference': {'rank': 8, 'learning_rate': 1e-5, 'steps': 1006,
        'trainable_parameters': reference_result['trainable_parameters'], 'supervised_tokens_seen': train_tokens,
        'endpoint_valid_loss': reference_result['selected_valid_loss'],
        'training_token_weighted_loss': sum(r['loss']*r['supervised_tokens'] for r in reference_steps)/train_tokens,
        'training_update_seconds': sum(r['seconds'] for r in reference_steps),
        'peak_training_metal_gb': reference_result['peak_metal_gb'],
        'selected_adapter': reference_result['selected_adapter'], 'timing_scope': 'Historical serial run',
        'format_risk_records': 10, 'caps': 0, 'empty': 0}}
    sources, raw, logs = {}, {}, {'reference': reference_steps}
    for path in args.runs:
        path = path.resolve()
        manifest, result = verify_run(root, path)
        arm = result['arm']
        if arm in results or result['status'] != 'PASS' or result['steps'] != 1006 or result['selected_step'] != 1006:
            raise ValueError('Duplicate arm or incompatible endpoint')
        if not result['reload_greedy_equal'] or not result['base_weight_unchanged'] or result['supervised_tokens_seen'] != train_tokens:
            raise ValueError('Technical checks or token budget mismatch')
        if json.loads((path/'inputs/training_order.json').read_text())['ids'] != reference_order:
            raise ValueError('Training order changed')
        rows = read_jsonl(path/'outputs/translations.local.jsonl')
        if len(rows) != 200 or [(r['segment_id'], r['group_id']) for r in rows] != [(r['segment_id'], r['group_id']) for r in original]:
            raise ValueError('Missing or mismatched validation translation')
        raw[arm], results[arm] = rows, result
        logs[arm] = read_jsonl(path/'logs/train_steps.jsonl')
        if [r['segment_id'] for r in logs[arm]] != reference_order:
            raise ValueError('Logged training order mismatch')
        if result['rank'] == 8:
            if abs(logs[arm][0]['loss']-reference_steps[0]['loss']) > 1e-7 or abs(logs[arm][0]['gradient_norm_before_clip']-reference_steps[0]['gradient_norm_before_clip']) > 1e-5:
                raise ValueError('Rank8 initial forward/gradient differs from the original before applying learning rate')
        sources[arm] = {'run': str(path.relative_to(root)), 'manifest_sha256': sha(path/'run-manifest.json')}
    write_json(output/'analysis-started.json', {'utc': datetime.now(timezone.utc).isoformat(), 'sources': sources})
    for name in ('analyze_sft_ablation.py', 'grpo_client.py', 'grpo_reward_worker.py', 'grpo_rewards.py', 'sft_support.py'):
        shutil.copyfile(root/'scripts'/name, output/name)
    shutil.copyfile(root/'env/evaluation-20260922.lock.txt', output/'evaluation.lock.txt')
    client = RewardClient(root, output/'comet_worker.log', 'mps')
    worker = client.ready
    try:
        for arm, rows in raw.items():
            response = client.request(op='score', lexical_metrics=True, samples=[
                {'src': old['source'], 'ref': old['reference'], 'mt': r['raw_text'].strip()}
                for old, r in zip(original, rows)])
            if len(response['scores']) != 200:
                raise ValueError('Missing COMET score')
            for row, value in zip(rows, response['scores']):
                row['COMET'] = value
            write_json(output/f'{arm}_scores.local.json', rows)
            results[arm].update(COMET=float(np.mean(response['scores'])), BLEU=response['BLEU'], chrF=response['chrF'])
            print(json.dumps({'arm': arm, **{k: results[arm][k] for k in ('COMET', 'BLEU', 'chrF')}}, ensure_ascii=False), flush=True)
    finally:
        client.close()
    texts = {'base': [r['base'] for r in original], 'reference': [r['sft'] for r in original], 'deepseek': [r['deepseek'] for r in original]}
    comet = {'base': np.array([r['base_COMET'] for r in original]), 'reference': np.array([r['sft_COMET'] for r in original]), 'deepseek': np.array([r['deepseek_COMET'] for r in original])}
    for arm, rows in raw.items():
        texts[arm] = [r['raw_text'].strip() for r in rows]
        comet[arm] = np.array([r['COMET'] for r in rows])
    aggregate, bootstrap, signatures, groups, lexical = paired_metrics(texts, comet, original)
    for metric in aggregate:
        for arm, old_arm in [('base', 'base'), ('reference', 'sft'), ('deepseek', 'deepseek')]:
            if abs(aggregate[metric][arm]-old_summary['metrics'][metric][old_arm]) > 1e-8:
                raise ValueError('Historical metric not reproduced')
        for arm in raw:
            if abs(aggregate[metric][arm]-results[arm][metric]) > 1e-8:
                raise ValueError('Worker and analysis metric mismatch')
    contrasts, deltas = {}, {}
    for arm in raw:
        for reference in ('reference', 'deepseek'):
            key = arm+'_minus_'+reference
            contrasts[key], deltas[key] = {}, {}
            for metric in aggregate:
                diff = bootstrap[metric][arm]-bootstrap[metric][reference]
                contrasts[key][metric] = {'delta': aggregate[metric][arm]-aggregate[metric][reference],
                    'paired_group_bootstrap_95_percent': [float(x) for x in np.quantile(diff, [.025, .975])]}
                deltas[key][metric] = diff.tolist()
    rows, changes = [], {}
    for i, old in enumerate(original):
        row = dict(old)
        for arm in raw:
            row[arm] = texts[arm][i]
            row[arm+'_COMET'] = float(comet[arm][i])
            row[arm+'_COMET_delta_vs_reference'] = float(comet[arm][i]-comet['reference'][i])
            row[arm+'_format_risk_flags'] = raw[arm][i]['format_risk_flags']
            row[arm+'_chrF'] = lexical['chrF'].sentence_score(texts[arm][i], [old['reference']]).score
        rows.append(row)
    for arm in raw:
        delta = comet[arm]-comet['reference']
        changes[arm] = {'higher': int((delta > 1e-8).sum()), 'lower': int((delta < -1e-8).sum()),
            'equal_within_1e_8': int((np.abs(delta) <= 1e-8).sum()),
            'identical_texts': sum(a == b for a, b in zip(texts[arm], texts['reference']))}
    loss_curves = {}
    for arm in results:
        path = reference_run if arm == 'reference' else root/sources[arm]['run']
        loss_curves[arm] = [{'step': int(p.stem.split('_')[-1]), 'loss': json.loads(p.read_text())['loss']}
                           for p in sorted((path/'outputs').glob('valid_step_*.json'))]
    summary = {'scope': 'SINGLE_SEED_VALIDATION_DEVELOPMENT_ONLY', 'records': 200, 'groups': groups,
        'results': results, 'aggregate_metrics': aggregate, 'contrasts': contrasts, 'change_counts': changes,
        'loss_curves': loss_curves, 'signatures': signatures, 'sources': sources,
        'reference_comparison_sha256': sha(root/'reports/validation-2026-09-22-v2/comparison.local.json'),
        'bootstrap': {'unit': 'leakage_group', 'resamples': 2000, 'seed': 42, 'same_draws_all_systems': True, 'multiplicity_adjustment': False},
        'checks': {'all_run_hashes_verified': True, 'matched_order_and_supervised_tokens': True,
                   'all_200_pairs_reconciled': True, 'public_sacrebleu_resamples_checked': True},
        'comet_worker': worker, 'packages': {p: metadata.version(p) for p in ('sacrebleu', 'numpy', 'unbabel-comet')},
        'limitations': ['One training seed; rank changes random tensor shapes', 'Validation is reused for development',
            'Descriptive intervals, no multiple-comparison correction', 'COMET differences are not human win rates',
            'Known reference issue retained; project references are not certified gold',
            'Concurrent GPU timings cannot establish intrinsic speed or energy improvements',
            'No test/challenge generation and no new DeepSeek API calls']}
    write_json(output/'summary.json', summary)
    write_json(output/'comparison.local.json', rows)
    write_json(output/'bootstrap_deltas.json', deltas)
    write_json(output/'training_steps.json', logs)
    write_json(output/'analysis-manifest.json', {'completed_utc': datetime.now(timezone.utc).isoformat(),
        'files': [{'path': p.name, 'bytes': p.stat().st_size, 'sha256': sha(p)} for p in sorted(output.iterdir())
                  if p.is_file() and p.suffix != '.md' and p.name != 'analysis-manifest.json']})
    print(json.dumps({'contrasts': contrasts, 'changes': changes}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
