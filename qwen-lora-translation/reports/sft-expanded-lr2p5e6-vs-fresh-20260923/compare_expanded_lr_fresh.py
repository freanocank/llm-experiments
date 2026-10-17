#!/usr/bin/env python3
"""Paired same-data validation comparison of expanded fresh and half-rate SFT."""

import argparse
import json
from pathlib import Path
import shutil

import numpy as np

from analyze_sft_ablation import paired_metrics
from sft_support import sha, write_json, utc


ROOT = Path(__file__).resolve().parents[1]
FRESH = ROOT / 'reports/sft-expanded-expanded_fresh-20260923'
LOW = ROOT / 'reports/sft-expanded-expanded_lr2p5e6-20260923'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(exist_ok=False)
    fresh = json.loads((FRESH / 'comparison.local.json').read_text())
    low = json.loads((LOW / 'comparison.local.json').read_text())
    assert len(fresh) == len(low) == 200
    keys = ('segment_id', 'group_id', 'source', 'reference', 'deepseek', 'sft')
    assert all(all(a[k] == b[k] for k in keys) for a, b in zip(fresh, low))
    assert len({r['segment_id'] for r in fresh}) == 200
    texts = {
        'fresh': [r['expanded_fresh'] for r in fresh],
        'low_rate': [r['expanded_lr2p5e6'] for r in low],
        'deepseek': [r['deepseek'] for r in fresh],
    }
    comet = {
        'fresh': np.array([r['expanded_fresh_COMET'] for r in fresh]),
        'low_rate': np.array([r['expanded_lr2p5e6_COMET'] for r in low]),
        'deepseek': np.array([r['deepseek_COMET'] for r in fresh]),
    }
    assert all(np.isfinite(v).all() for v in comet.values())
    aggregate, boot, signatures, groups, _ = paired_metrics(texts, comet, fresh)
    contrasts = {}
    for reference in ('fresh', 'deepseek'):
        name = 'low_rate_minus_' + reference
        contrasts[name] = {
            metric: {
                'delta': values['low_rate'] - values[reference],
                'paired_group_bootstrap_95_percent': np.quantile(
                    boot[metric]['low_rate'] - boot[metric][reference], [.025, .975]
                ).tolist(),
            }
            for metric, values in aggregate.items()
        }
    write_json(output / 'summary.json', {
        'utc': utc(),
        'scope': 'EXPLORATORY_SAME_200_VALIDATION_NOT_FINAL_TEST',
        'records': 200,
        'groups': groups,
        'aggregate_metrics': aggregate,
        'contrasts': contrasts,
        'signatures': signatures,
        'bootstrap': {'resamples': 2000, 'seed': 42, 'unit': 'leakage_group', 'multiplicity_adjustment': False},
        'sources': {
            str((FRESH / 'comparison.local.json').relative_to(ROOT)): sha(FRESH / 'comparison.local.json'),
            str((LOW / 'comparison.local.json').relative_to(ROOT)): sha(LOW / 'comparison.local.json'),
        },
    })
    write_json(output / 'bootstrap_deltas.json', {
        name: {metric: (boot[metric]['low_rate'] - boot[metric][reference]).tolist()
               for metric in boot}
        for name, reference in [('low_rate_minus_fresh', 'fresh'), ('low_rate_minus_deepseek', 'deepseek')]
    })
    write_json(output / 'comparison.local.json', [
        {
            'segment_id': a['segment_id'], 'group_id': a['group_id'],
            'source': a['source'], 'reference': a['reference'],
            'fresh': a['expanded_fresh'], 'fresh_COMET': a['expanded_fresh_COMET'],
            'low_rate': b['expanded_lr2p5e6'], 'low_rate_COMET': b['expanded_lr2p5e6_COMET'],
            'deepseek': a['deepseek'], 'deepseek_COMET': a['deepseek_COMET'],
        }
        for a, b in zip(fresh, low)
    ])
    shutil.copyfile(__file__, output / Path(__file__).name)
    shutil.copyfile(ROOT / 'scripts/analyze_sft_ablation.py', output / 'analyze_sft_ablation.py')
    write_json(output / 'manifest.json', {'files': [
        {'path': p.name, 'sha256': sha(p)} for p in sorted(output.iterdir()) if p.is_file()
    ]})
    print(json.dumps(contrasts, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
