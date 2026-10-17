#!/usr/bin/env python3
"""Compare the predeclared v1/v2 real-data SFT trial on frozen development rows."""
import argparse
import json
from pathlib import Path
import shutil

import numpy as np

from analyze_sft_ablation import paired_metrics
from compare_expanded_candidate import load_report
from sft_support import read_jsonl, sha, utc, write_json


ROOT = Path(__file__).resolve().parents[1]
CONTROL = ROOT / 'runs/2026-09-23_sft_expanded_depth32_02'
CANDIDATE = ROOT / 'runs/2026-09-23_sft_expanded_depth32_lore_ui_01'
STABLE = ('model', 'base_sha256', 'reference', 'checkpoint_selection',
          'selection_excludes_untrained_initializer', 'epochs', 'batch_size',
          'seed', 'last_blocks', 'lora_direct_scale', 'dropout', 'optimizer',
          'lr_schedule', 'gradient_clip_norm', 'max_sequence_tokens',
          'truncation', 'same_prompt_and_validation', 'rank', 'learning_rate',
          'initialization', 'new_data_are_original_project_translations')
IDENTITY = ('segment_id', 'group_id', 'source', 'reference',
            'deepseek', 'deepseek_COMET')


def verify_predeclared_data():
    old = json.loads((CONTROL / 'inputs/config.json').read_text())
    new = json.loads((CANDIDATE / 'inputs/config.json').read_text())
    for field in STABLE:
        if old[field] != new[field]:
            raise ValueError('Other training setting changed: ' + field)
    expected = {
        'dataset': ('data/prepared/ek2-expanded-sft-v1',
                    'data/prepared/ek2-expanded-sft-v2-lore-ui'),
        'train_count': (6463, 6928),
        'supervised_tokens': (179858, 193092),
        'validation_steps': ([1000, 2000, 3000, 4000, 5000, 6000, 6463],
                             [1000, 2000, 3000, 4000, 5000, 6000, 6928]),
    }
    for field, values in expected.items():
        if (old[field], new[field]) != values:
            raise ValueError('Predeclared data/step change differs: ' + field)
    for cfg in (old, new):
        package = ROOT / cfg['dataset']
        manifest = json.loads((package / 'manifest.json').read_text())
        if sha(package / 'manifest.json') != cfg['dataset_manifest_sha256']:
            raise ValueError('Dataset manifest changed')
        for item in manifest['files']:
            if sha(package / item['path']) != item['sha256']:
                raise ValueError('Dataset file changed: ' + item['path'])
    first = ROOT / old['dataset']
    second = ROOT / new['dataset']
    prior = read_jsonl(first / 'canonical/train_sft.jsonl')
    expanded = read_jsonl(second / 'canonical/train_sft.jsonl')
    if len(prior) != 6463 or len(expanded) != 6928 or expanded[:6463] != prior:
        raise ValueError('v2 must keep all 6463 v1 training rows unchanged')
    added = expanded[6463:]
    if len({r['segment_id'] for r in added}) != 465 or \
            {r['module'] for r in added} != {'lore_description', 'ui_misc'}:
        raise ValueError('Unexpected real-data additions')
    for relative in ('canonical/valid.jsonl', 'prompt.json'):
        if sha(first / relative) != sha(second / relative):
            raise ValueError('Validation or prompt changed: ' + relative)
    if sha(CONTROL / 'inputs/runtime_source_manifest.json') != \
            sha(CANDIDATE / 'inputs/runtime_source_manifest.json'):
        raise ValueError('MLX runtime source changed')
    left = json.loads((CONTROL / 'run-manifest.json').read_text())
    right = json.loads((CANDIDATE / 'run-manifest.json').read_text())
    if left['generation'] != right['generation']:
        raise ValueError('Generation settings changed')
    return {'old_train': len(prior), 'new_train': len(expanded),
            'added_real': len(added), 'added_modules': {
                module: sum(r['module'] == module for r in added)
                for module in ('lore_description', 'ui_misc')},
            'same_valid_and_prompt': True, 'same_runtime_and_generation': True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--control-report', type=Path)
    parser.add_argument('--candidate-report', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--preflight-data-only', action='store_true')
    args = parser.parse_args()
    data = verify_predeclared_data()
    if args.preflight_data_only:
        print(json.dumps({'status': 'DATA_AND_CONFIG_PREFLIGHT_ONLY', **data},
                         ensure_ascii=False))
        return
    if not all((args.control_report, args.candidate_report, args.output)):
        parser.error('Full analysis requires both reports and a new output path')
    output = args.output.resolve()
    if output.exists():
        raise ValueError('Use a new report directory')
    a, controls, control_run, control_result, control_summary = load_report(args.control_report)
    b, candidates, candidate_run, candidate_result, candidate_summary = load_report(args.candidate_report)
    if control_run != CONTROL or candidate_run != CANDIDATE or \
            a != 'expanded_depth32' or b != 'expanded_depth32_lore_ui':
        raise ValueError('Reports are not the predeclared runs')
    if any(any(x[k] != y[k] for k in IDENTITY)
           for x, y in zip(controls, candidates)):
        raise ValueError('Validation identity, source, reference or API cache differs')
    if control_result['steps'] != 6463 or candidate_result['steps'] != 6928:
        raise ValueError('Training did not reach the planned endpoints')
    texts = {'control': [r[a] for r in controls],
             'candidate': [r[b] for r in candidates],
             'deepseek_original': [r['deepseek'] for r in controls]}
    comet = {'control': np.array([r[a + '_COMET'] for r in controls]),
             'candidate': np.array([r[b + '_COMET'] for r in candidates]),
             'deepseek_original': np.array([r['deepseek_COMET'] for r in controls])}
    if not all(np.isfinite(values).all() for values in comet.values()):
        raise ValueError('Missing/nonfinite per-row COMET')
    aggregate, boot, signatures, groups, _ = paired_metrics(texts, comet, controls)
    if groups != 21:
        raise ValueError('Expected 21 frozen leakage groups')
    for label, prior, arm in (('control', control_summary, a),
                              ('candidate', candidate_summary, b)):
        for metric in ('COMET', 'BLEU', 'chrF'):
            if abs(aggregate[metric][label] -
                   prior['aggregate_metrics'][metric][arm]) > 1e-8:
                raise ValueError('Source report metric did not reproduce')
    repeats_path = ROOT / 'reports/deepseek-repeat-scores-20260923'
    repeat_manifest = json.loads((repeats_path / 'analysis-manifest.json').read_text())
    for item in repeat_manifest['files']:
        if sha(repeats_path / item['path']) != item['sha256']:
            raise ValueError('DeepSeek repeat source changed')
    repeats = json.loads((repeats_path / 'summary.json').read_text())
    if repeats['new_complete_rounds'] != 10 or repeats['records_per_round'] != 200:
        raise ValueError('DeepSeek repeat benchmark incomplete')
    means = {m: repeats['ten_round_statistics'][m]['mean']
             for m in ('COMET', 'BLEU', 'chrF')}
    contrasts = {}
    bootstrap = {}
    for reference in ('control', 'deepseek_original'):
        key = 'candidate_minus_' + reference
        bootstrap[key] = {metric: (boot[metric]['candidate'] -
                                   boot[metric][reference]).tolist()
                          for metric in aggregate}
        contrasts[key] = {metric: {
            'delta': aggregate[metric]['candidate'] - aggregate[metric][reference],
            'paired_group_bootstrap_95_percent':
                np.quantile(bootstrap[key][metric], [.025, .975]).tolist()}
            for metric in aggregate}
    output.mkdir(parents=True)
    write_json(output / 'summary.json', {
        'utc': utc(), 'scope': 'EXPLORATORY_SAME_200_DEVELOPMENT_NOT_FINAL_TEST',
        'data_change': data, 'groups': groups, 'aggregate_metrics': aggregate,
        'contrasts': contrasts, 'deepseek_ten_round_mean': means,
        'candidate_minus_deepseek_ten_round_mean': {
            m: aggregate[m]['candidate'] - means[m] for m in means},
        'candidate_exceeds_both_deepseek_ten_round_means': all(
            aggregate[m]['candidate'] > means[m] for m in ('COMET', 'BLEU')),
        'deepseek_rounds_exceeded_on_both': sum(
            all(aggregate[m]['candidate'] > row[m] for m in ('COMET', 'BLEU'))
            for row in repeats['per_round']),
        'signatures': signatures,
        'bootstrap': {'unit': 'leakage_group', 'resamples': 2000, 'seed': 42,
                      'multiplicity_adjustment': False},
        'limitations': ['The 200 development records were inspected repeatedly',
                        'Training data and number of optimizer updates changed together',
                        'Single local seed; final test and challenge not used'],
        'sources': {str(path.resolve().relative_to(ROOT) / 'analysis-manifest.json'):
                    sha(path / 'analysis-manifest.json')
                    for path in (args.control_report, args.candidate_report, repeats_path)}})
    write_json(output / 'comparison.local.json', [{
        **{key: left[key] for key in IDENTITY},
        'control': left[a], 'control_COMET': left[a + '_COMET'],
        'candidate': right[b], 'candidate_COMET': right[b + '_COMET']}
        for left, right in zip(controls, candidates)])
    write_json(output / 'bootstrap_deltas.json', bootstrap)
    shutil.copyfile(__file__, output / Path(__file__).name)
    write_json(output / 'manifest.json', {'files': [
        {'path': p.name, 'sha256': sha(p)}
        for p in sorted(output.iterdir()) if p.is_file()]})
    print(json.dumps({'metrics': aggregate,
                      'both_above_ten_round_mean': all(
                          aggregate[m]['candidate'] > means[m]
                          for m in ('COMET', 'BLEU'))}, ensure_ascii=False))


if __name__ == '__main__':
    main()
