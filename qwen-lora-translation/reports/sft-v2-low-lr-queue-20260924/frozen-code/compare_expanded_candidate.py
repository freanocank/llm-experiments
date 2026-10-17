#!/usr/bin/env python3
"""Compare two completed expanded-SFT reports on the frozen validation set."""
import argparse
import json
from pathlib import Path
import shutil

import numpy as np

from analyze_sft_ablation import paired_metrics, verify_run
from sft_support import read_jsonl, sha, utc, write_json


ROOT = Path(__file__).resolve().parents[1]
IDENTITY = ('segment_id', 'group_id', 'source', 'reference', 'deepseek', 'deepseek_COMET')
CONTROL_FIELDS = ('model', 'base_sha256', 'dataset', 'dataset_manifest_sha256',
                  'train_count', 'supervised_tokens', 'validation_steps',
                  'checkpoint_selection', 'epochs', 'batch_size', 'seed',
                  'lora_direct_scale', 'dropout', 'optimizer',
                  'lr_schedule', 'gradient_clip_norm', 'max_sequence_tokens',
                  'truncation', 'same_prompt_and_validation')


def load_report(path):
    path = path.resolve()
    manifest = json.loads((path / 'analysis-manifest.json').read_text())
    names = [item['path'] for item in manifest['files']]
    if len(names) != len(set(names)) or not {'summary.json', 'comparison.local.json'}.issubset(names):
        raise ValueError(f'Incomplete analysis manifest: {path}')
    for item in manifest['files']:
        source = (path / item['path']).resolve()
        if not source.is_relative_to(path) or sha(source) != item['sha256']:
            raise ValueError(f'Analysis file changed: {source}')
    summary = json.loads((path / 'summary.json').read_text())
    if summary['records'] != 200 or summary['groups'] != 21 or len(summary['results']) != 1:
        raise ValueError('Expected one complete 200-row/21-group report')
    arm = next(iter(summary['results']))
    if arm + '_scores.local.json' not in names:
        raise ValueError('Per-row COMET scores are not sealed')
    rows = json.loads((path / 'comparison.local.json').read_text())
    scored = json.loads((path / (arm + '_scores.local.json')).read_text())
    run = ROOT / summary['sources'][arm]['run']
    _, result = verify_run(ROOT, run)
    if summary['sources'][arm]['manifest_sha256'] != sha(run / 'run-manifest.json') or result != summary['results'][arm]:
        raise ValueError('Scored report differs from completed run')
    raw = read_jsonl(run / 'outputs/translations.local.jsonl')
    if len(rows) != len(scored) or len(scored) != len(raw) or len(rows) != 200:
        raise ValueError('Incomplete score, comparison, or raw output')
    for row, score, output in zip(rows, scored, raw):
        if any(row[key] != output[key] or score[key] != output[key]
               for key in ('segment_id', 'group_id')):
            raise ValueError('Scored output identity differs')
        if row[arm] != output['raw_text'].strip() or score['raw_text'] != output['raw_text']:
            raise ValueError('Scored output text differs')
        if row[arm + '_COMET'] != score['COMET']:
            raise ValueError('Cached per-row COMET differs')
    if result['status'] != 'PASS' or result['translations'] != 200 or result['caps'] or result['empty']:
        raise ValueError('Run did not produce 200 complete uncapped translations')
    return arm, rows, run, result, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--control-report', type=Path, required=True)
    parser.add_argument('--candidate-report', type=Path, required=True)
    parser.add_argument('--changed-field', choices=('rank', 'learning_rate', 'last_blocks'), required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        raise ValueError('Use a new output directory')
    a, controls, control_run, control_result, control_summary = load_report(args.control_report)
    b, candidates, candidate_run, candidate_result, candidate_summary = load_report(args.candidate_report)
    if a == b or len({r['segment_id'] for r in controls}) != 200:
        raise ValueError('Duplicate arm or validation identity')
    if any(any(x[k] != y[k] for k in IDENTITY) for x, y in zip(controls, candidates)):
        raise ValueError('Different validation identities, references, or DeepSeek cache')
    control_config = json.loads((control_run / 'inputs/config.json').read_text())
    candidate_config = json.loads((candidate_run / 'inputs/config.json').read_text())
    for field in CONTROL_FIELDS:
        if control_config[field] != candidate_config[field]:
            raise ValueError(f'Training control changed: {field}')
    if (control_config['last_blocks'] != candidate_config['last_blocks']) != (args.changed_field == 'last_blocks'):
        raise ValueError('Unexpected change or no change: last_blocks')
    if args.changed_field == 'last_blocks' and (control_config['last_blocks'], candidate_config['last_blocks']) != (16, 32):
        raise ValueError('Expected the planned 16-to-32-block coverage change')
    for field in ('rank', 'learning_rate', 'initialization'):
        if (control_result[field] != candidate_result[field]) != (field == args.changed_field):
            raise ValueError(f'Unexpected change or no change: {field}')
    if control_result['initialization'] != 'fresh_base':
        raise ValueError('Expected both arms to start from the same base')
    for name in ('training_order.json', 'matched_control.json', 'runtime_source_manifest.json'):
        if sha(control_run / 'inputs' / name) != sha(candidate_run / 'inputs' / name):
            raise ValueError(f'Training provenance differs: {name}')
    texts = {'control': [r[a] for r in controls],
             'candidate': [r[b] for r in candidates],
             'deepseek': [r['deepseek'] for r in controls]}
    comet = {'control': np.array([r[a + '_COMET'] for r in controls]),
             'candidate': np.array([r[b + '_COMET'] for r in candidates]),
             'deepseek': np.array([r['deepseek_COMET'] for r in controls])}
    if not all(np.isfinite(values).all() for values in comet.values()):
        raise ValueError('Missing or nonfinite per-row COMET')
    aggregate, boot, signatures, groups, _ = paired_metrics(texts, comet, controls)
    for label, prior, field in (('control', control_summary, a), ('candidate', candidate_summary, b)):
        for metric in ('COMET', 'BLEU', 'chrF'):
            if abs(aggregate[metric][label] - prior['aggregate_metrics'][metric][field]) > 1e-8:
                raise ValueError(f'Aggregate does not reproduce source: {label}/{metric}')
    if groups != 21:
        raise ValueError('Expected 21 frozen leakage groups')
    contrasts = {}
    bootstrap = {}
    for reference in ('control', 'deepseek'):
        key = 'candidate_minus_' + reference
        bootstrap[key] = {metric: (boot[metric]['candidate'] - boot[metric][reference]).tolist()
                          for metric in aggregate}
        contrasts[key] = {metric: {'delta': aggregate[metric]['candidate'] - aggregate[metric][reference],
                                   'paired_group_bootstrap_95_percent':
                                       np.quantile(bootstrap[key][metric], [.025, .975]).tolist()}
                          for metric in aggregate}
    output.mkdir(parents=True)
    write_json(output / 'summary.json', {
        'utc': utc(), 'scope': 'EXPLORATORY_SAME_200_VALIDATION_NOT_FINAL_TEST',
        'records': 200, 'groups': groups, 'control_arm': a, 'candidate_arm': b,
        'single_training_change': args.changed_field, 'aggregate_metrics': aggregate,
        'contrasts': contrasts, 'signatures': signatures,
        'bootstrap': {'resamples': 2000, 'seed': 42, 'unit': 'leakage_group',
                      'multiplicity_adjustment': False},
        'sources': {str(args.control_report.resolve().relative_to(ROOT) / 'analysis-manifest.json'):
                        sha(args.control_report / 'analysis-manifest.json'),
                    str(args.candidate_report.resolve().relative_to(ROOT) / 'analysis-manifest.json'):
                        sha(args.candidate_report / 'analysis-manifest.json')},
        'test_challenge': 'NOT_USED',
    })
    write_json(output / 'bootstrap_deltas.json', bootstrap)
    write_json(output / 'comparison.local.json', [{
        **{k: first[k] for k in IDENTITY},
        'control': first[a], 'control_COMET': first[a + '_COMET'],
        'candidate': second[b], 'candidate_COMET': second[b + '_COMET'],
    } for first, second in zip(controls, candidates)])
    shutil.copyfile(__file__, output / Path(__file__).name)
    shutil.copyfile(ROOT / 'scripts/analyze_sft_ablation.py', output / 'analyze_sft_ablation.py')
    write_json(output / 'manifest.json', {'files': [
        {'path': f.name, 'sha256': sha(f)} for f in sorted(output.iterdir()) if f.is_file()
    ]})
    print(json.dumps({'aggregate_metrics': aggregate, 'contrasts': contrasts}, ensure_ascii=False))


if __name__ == '__main__':
    main()
