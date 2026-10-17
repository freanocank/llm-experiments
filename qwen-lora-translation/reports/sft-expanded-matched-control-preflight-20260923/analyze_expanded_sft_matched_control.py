#!/usr/bin/env python3
"""Supplement completed expanded-SFT reports using the actual lr5e6 control.

All COMET scores are cached. No model, scorer, generation or training is started.
--preflight-only verifies the historical control and reproduces its metrics; it
does not stand in for analysis of expanded runs that have not finished.
"""
import argparse
from importlib import metadata
import json
from pathlib import Path
import shutil

import numpy as np

from analyze_sft_ablation import paired_metrics, verify_run
from sft_support import read_jsonl, sha, utc, write_json


ROOT = Path(__file__).resolve().parents[1]
IDENTITY = ('segment_id', 'group_id', 'source', 'reference')
ARMS = ('expanded_fresh', 'expanded_continue')


def read_json(path):
    return json.loads(Path(path).read_text())


def receipt(path):
    path = Path(path).resolve()
    return {'path': str(path.relative_to(ROOT)), 'bytes': path.stat().st_size,
            'sha256': sha(path)}


def verify_report(folder, manifest_name, required):
    """Check every sealed file, including the files this analysis consumes."""
    manifest_path = folder / manifest_name
    manifest = read_json(manifest_path)
    names = [item['path'] for item in manifest['files']]
    if len(names) != len(set(names)) or not set(required).issubset(names):
        raise ValueError('Report manifest omits or duplicates required files: ' + str(folder))
    for item in manifest['files']:
        path = (folder / item['path']).resolve()
        if not path.is_relative_to(folder.resolve()) or sha(path) != item['sha256']:
            raise ValueError('Report artifact changed: ' + str(path))
    return {'manifest': receipt(manifest_path), 'verified_files': manifest['files']}


def require_pairs(rows, expected):
    if len(rows) != 200 or len(expected) != 200:
        raise ValueError('Exactly 200 validation rows are required; no partial analysis')
    if len({r['segment_id'] for r in rows}) != 200:
        raise ValueError('Duplicate validation identity')
    for index, (row, reference) in enumerate(zip(rows, expected), 1):
        if any(row[key] != reference[key] for key in IDENTITY):
            raise ValueError(f'Validation identity/source/reference mismatch at row {index}')


def score_vector(rows, column):
    values = np.array([r[column] for r in rows], dtype=float)
    if len(values) != 200 or not np.isfinite(values).all():
        raise ValueError('Missing or nonfinite cached COMET scores: ' + column)
    return values


def check_metrics(aggregate, saved, mapping):
    for metric in ('COMET', 'BLEU', 'chrF'):
        for current, previous in mapping.items():
            value = saved[metric][previous]
            if not np.isfinite(value) or abs(aggregate[metric][current] - value) > 1e-8:
                raise ValueError(f'Cached metric not reproduced: {metric}/{current}')


def load_control(protocol_path):
    protocol = read_json(protocol_path)
    factorial = ROOT / 'reports/sft-factorial-20260922'
    ablation = ROOT / 'reports/sft-ablation-2026-09-22'
    provenance = {
        'protocol': receipt(protocol_path),
        'factorial': verify_report(factorial, 'factorial-manifest.json',
                                  ['factorial-summary.json', 'factorial-comparison.local.json']),
        'ablation': verify_report(ablation, 'analysis-manifest.json',
                                 ['summary.json', 'comparison.local.json', 'lr5e6_scores.local.json'])}
    summary = read_json(factorial / 'factorial-summary.json')
    prior = read_json(ablation / 'summary.json')
    if summary['source_reports']['old_manifest_sha256'] != sha(ablation / 'analysis-manifest.json'):
        raise ValueError('Factorial report no longer points to the verified ablation report')
    reference = protocol['reference']
    run = ROOT / reference['run']
    _, result = verify_run(ROOT, run)
    if prior['sources']['lr5e6'] != {'run': reference['run'], 'manifest_sha256': sha(run / 'run-manifest.json')}:
        raise ValueError('Cached lr5e6 scores are not from the declared initialization run')
    if (result['status'], result['arm'], result['rank'], result['learning_rate']) != ('PASS', 'lr5e6', 8, 5e-6):
        raise ValueError('Unexpected matched control')
    if result['selected_adapter'] != reference['adapter']:
        raise ValueError('Control adapter is not the expanded protocol initializer')
    for saved in (summary['results']['lr5e6'], prior['results']['lr5e6']):
        if any(saved[key] != value for key, value in result.items()):
            raise ValueError('Cached control run metadata differs')
    selected = next(c for c in result['checkpoints'] if c['step'] == result['selected_step'])
    adapter = ROOT / reference['adapter'] / 'adapters.safetensors'
    if selected['path'] != reference['adapter'] or selected['sha256'] != reference['adapter_sha256'] or sha(adapter) != reference['adapter_sha256']:
        raise ValueError('Declared initializer, run checkpoint and actual adapter hashes differ')
    rows = read_json(factorial / 'factorial-comparison.local.json')
    original = read_json(ablation / 'comparison.local.json')
    canonical_path = ROOT / 'data/prepared/ek2-real-v0.1/canonical/valid.jsonl'
    canonical = [{'segment_id': r['segment_id'], 'group_id': r['leakage_group_id'],
                  'source': r['source'], 'reference': r['target']}
                 for r in read_jsonl(canonical_path)]
    require_pairs(rows, canonical)
    require_pairs(original, canonical)
    raw = read_jsonl(run / 'outputs/translations.local.jsonl')
    cached = read_json(ablation / 'lr5e6_scores.local.json')
    if len(raw) != 200 or len(cached) != 200:
        raise ValueError('Control raw output or cached score count differs')
    for a, b, source, score in zip(rows, original, raw, cached):
        for key in ('base', 'sft', 'deepseek', 'lr5e6'):
            if a[key] != b[key] or a[key + '_COMET'] != b[key + '_COMET']:
                raise ValueError('Factorial cached control/baseline differs from its source')
        if any(source[k] != a[k] or score[k] != a[k] for k in ('segment_id', 'group_id')):
            raise ValueError('Control raw/scored identities differ')
        if source['raw_text'] != score['raw_text'] or source['raw_text'].strip() != a['lr5e6'] or score['COMET'] != a['lr5e6_COMET']:
            raise ValueError('Control cached translation/score differs from the verified raw run')
    provenance.update(control_run_manifest=receipt(run / 'run-manifest.json'),
                      control_result=receipt(run / 'outputs/result.json'),
                      control_adapter=receipt(adapter), canonical_validation=receipt(canonical_path))
    return protocol, rows, summary, provenance


def load_expanded(folder, protocol_path, protocol, canonical):
    sealed = verify_report(folder, 'analysis-manifest.json', ['summary.json', 'comparison.local.json'])
    summary = read_json(folder / 'summary.json')
    rows = read_json(folder / 'comparison.local.json')
    require_pairs(rows, canonical)
    if summary['records'] != 200 or summary['groups'] != 21 or summary['scope'] != 'EXPLORATORY_VALIDATION_NOT_FINAL_TEST':
        raise ValueError('Unexpected expanded report scope or coverage')
    for a, b in zip(rows, canonical):
        for key in ('base', 'sft', 'deepseek'):
            if a[key] != b[key] or a[key + '_COMET'] != b[key + '_COMET']:
                raise ValueError('Expanded report historical baseline differs from the matched cache')
    results = summary['results']
    if not results or not set(results).issubset(ARMS):
        raise ValueError('Unexpected expanded arms')
    sealed_names = {item['path'] for item in sealed['verified_files']}
    provenance = {'report': sealed, 'runs': {}}
    for arm, saved in results.items():
        score_name = arm + '_scores.local.json'
        if score_name not in sealed_names:
            raise ValueError('Report does not seal all per-row cached scores')
        source = summary['sources'][arm]
        run = ROOT / source['run']
        _, result = verify_run(ROOT, run)
        if source['manifest_sha256'] != sha(run / 'run-manifest.json') or saved != result:
            raise ValueError('Expanded report no longer matches the completed run')
        if sha(run / 'inputs/frozen_protocol.json') != sha(protocol_path):
            raise ValueError('Expanded run used a different frozen protocol or initializer')
        arm_config = protocol['arms'][arm]
        if (result['status'], result['arm'], result['steps'], result['initialization']) != ('PASS', arm, protocol['train_count'], arm_config['initialization']):
            raise ValueError('Incomplete or incompatible expanded run')
        if result['rank'] != arm_config['rank'] or result['learning_rate'] != arm_config['learning_rate']:
            raise ValueError('Expanded run hyperparameters differ from the protocol')
        points = result['checkpoints']
        if [c['step'] for c in points] != protocol['validation_steps'] or not all(np.isfinite(c['loss']) for c in points):
            raise ValueError('Incomplete checkpoint schedule or loss')
        selected = min(points, key=lambda c: (c['loss'], c['step']))
        if (result['selected_step'], result['selected_adapter'], result['selected_valid_loss']) != (selected['step'], selected['path'], selected['loss']):
            raise ValueError('Expanded checkpoint selection differs from its declared rule')
        adapter = ROOT / selected['path'] / 'adapters.safetensors'
        if sha(adapter) != selected['sha256']:
            raise ValueError('Expanded selected adapter changed')
        raw = read_jsonl(run / 'outputs/translations.local.jsonl')
        scored = read_json(folder / score_name)
        if len(raw) != 200 or len(scored) != 200:
            raise ValueError('Incomplete expanded raw outputs or cached scores')
        for row, a, b in zip(rows, raw, scored):
            if any(a[k] != row[k] or b[k] != row[k] for k in ('segment_id', 'group_id')):
                raise ValueError('Expanded raw/scored identities differ')
            if a['raw_text'] != b['raw_text'] or row[arm] != a['raw_text'].strip() or row[arm + '_COMET'] != b['COMET']:
                raise ValueError('Expanded cache differs from verified raw translation/scoring')
        provenance['runs'][arm] = {'manifest': receipt(run / 'run-manifest.json'),
                                   'selected_adapter': receipt(adapter),
                                   'frozen_protocol': receipt(run / 'inputs/frozen_protocol.json')}
    return rows, summary, provenance


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reports', type=Path, nargs='+', default=[])
    parser.add_argument('--protocol', type=Path, default=ROOT / 'configs/sft_expanded_20260923.json')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--preflight-only', action='store_true')
    args = parser.parse_args()
    if args.preflight_only == bool(args.reports) or len(args.reports) > 2:
        parser.error('Use either one/two completed --reports or --preflight-only without reports')
    output = args.output.resolve()
    if output.exists():
        raise ValueError('Use a new report directory; existing evidence is immutable')
    protocol_path = args.protocol.resolve()
    protocol, rows, control_summary, provenance = load_control(protocol_path)
    fields = {'base': 'base', 'original_B': 'sft', 'lr5e6': 'lr5e6', 'deepseek': 'deepseek'}
    texts = {arm: [r[field] for r in rows] for arm, field in fields.items()}
    scores = {arm: score_vector(rows, field + '_COMET') for arm, field in fields.items()}
    comparison = [{k: r[k] for k in IDENTITY} for r in rows]
    for i, row in enumerate(comparison):
        for arm in texts:
            row[arm], row[arm + '_COMET'] = texts[arm][i], float(scores[arm][i])
    expanded_summaries, sources, results = [], {}, {}
    for folder in args.reports:
        report_rows, summary, source = load_expanded(folder.resolve(), protocol_path, protocol, rows)
        for arm, result in summary['results'].items():
            if arm in texts:
                raise ValueError('Duplicate expanded arm: ' + arm)
            texts[arm] = [r[arm] for r in report_rows]
            scores[arm] = score_vector(report_rows, arm + '_COMET')
            results[arm] = result
            for i, row in enumerate(comparison):
                row[arm], row[arm + '_COMET'] = texts[arm][i], float(scores[arm][i])
        expanded_summaries.append(summary)
        sources[str(folder.resolve().relative_to(ROOT))] = source
    aggregate, bootstrap, signatures, groups, _ = paired_metrics(texts, scores, rows)
    if groups != 21:
        raise ValueError('Expected the frozen 21 leakage groups')
    check_metrics(aggregate, control_summary['aggregate_metrics'],
                  {'base': 'base', 'original_B': 'reference', 'lr5e6': 'lr5e6', 'deepseek': 'deepseek'})
    for saved in expanded_summaries:
        mapping = {'base': 'base', 'original_B': 'sft', 'deepseek': 'deepseek'}
        check_metrics(aggregate, saved['aggregate_metrics'], {**mapping, **{a: a for a in saved['results']}})
    pairs = [(arm, 'lr5e6') for arm in ARMS if arm in results]
    pairs += [(arm, 'deepseek') for arm in ARMS if arm in results]
    if set(results) == set(ARMS):
        pairs.append(('expanded_continue', 'expanded_fresh'))
    contrasts, samples = {}, {}
    for arm, control in pairs:
        key = arm + '_minus_' + control
        contrasts[key], samples[key] = {}, {}
        for metric in aggregate:
            differences = bootstrap[metric][arm] - bootstrap[metric][control]
            contrasts[key][metric] = {'delta': aggregate[metric][arm] - aggregate[metric][control],
                'paired_group_bootstrap_95_percent': np.quantile(differences, [.025, .975]).tolist()}
            samples[key][metric] = differences.tolist()
    summary = {
        'status': 'CONTROL_PREFLIGHT_PASSED' if args.preflight_only else 'COMPLETE',
        'scope': 'HISTORICAL_CONTROL_ONLY_NO_EXPANDED_RESULT' if args.preflight_only else 'MATCHED_CONTROL_SUPPLEMENT_VALIDATION_ONLY',
        'utc': utc(), 'records': 200, 'groups': groups, 'aggregate_metrics': aggregate,
        'contrasts': contrasts, 'results': results, 'expanded_arms_analyzed': list(results),
        'control': {'field': 'lr5e6', **protocol['reference'],
                    'role': 'Matched small-data lr5e6 control; exact initializer of expanded_continue'},
        'signatures': signatures,
        'bootstrap': {'unit': 'leakage_group', 'resamples': 2000, 'seed': 42,
                      'same_draws_all_systems': True, 'multiplicity_adjustment': False},
        'checks': {'source_hashes_verified': True, 'initializer_adapter_exact': True,
                   'all_200_id_source_reference_pairs_exact': True, 'cached_metrics_reproduced': True,
                   'new_model_inference': False, 'expanded_analysis_executed': bool(results)},
        'packages': {name: metadata.version(name) for name in ('numpy', 'sacrebleu')},
        'limitations': ['Exploratory validation reused for checkpoint selection; no final-test claim',
            'Single seed; unadjusted descriptive bootstrap intervals',
            'Expanded fresh changes data size and update budget relative to lr5e6 control',
            'Expanded continue starts from development-selected lr5e6 and adds training with a fresh optimizer',
            'Original B has lr1e-5 and is not the continue initializer',
            'Cached automatic scores are not human translation-quality certification']}
    # No output is created until all source and metric checks have passed.
    output.mkdir(parents=True, exist_ok=False)
    for name, value in [('summary.json', summary), ('comparison.local.json', comparison),
                        ('bootstrap_deltas.json', samples),
                        ('input-provenance.json', {'control': provenance, 'expanded_reports': sources})]:
        write_json(output / name, value)
    for name in (Path(__file__).name, 'analyze_sft_ablation.py', 'sft_support.py', 'grpo_client.py'):
        shutil.copyfile(ROOT / 'scripts' / name, output / name)
    shutil.copyfile(protocol_path, output / 'frozen_protocol.json')
    write_json(output / 'analysis-manifest.json', {'completed_utc': utc(), 'files': [
        {'path': p.name, 'bytes': p.stat().st_size, 'sha256': sha(p)}
        for p in sorted(output.iterdir()) if p.is_file()]})
    print(json.dumps({'status': summary['status'], 'expanded_arms_analyzed': list(results),
                      'metrics': aggregate, 'contrasts': contrasts}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
