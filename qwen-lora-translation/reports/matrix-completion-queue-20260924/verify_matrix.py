#!/usr/bin/env python3
"""Read-back audit of complete development outputs and reported calculations."""
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np
from sacrebleu.metrics import BLEU, CHRF

QUEUE = Path(__file__).resolve().parent
ROOT = QUEUE.parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from final_eval_support import frozen, verify_file_list, check_result_ids
from sft_support import read_jsonl, sha, utc, write_json

run = ROOT/'runs/2026-09-24_shared_assets_valid_01'
report = ROOT/'reports/shared-assets-valid-20260924'
snapshot = frozen(run)
manifest = json.loads((report/'analysis-manifest.json').read_text())
verify_file_list(report, manifest['files'])
summary = json.loads((report/'summary.json').read_text())
rows = json.loads((report/'comparison.local.json').read_text())
boot = json.loads((report/'bootstrap_deltas.json').read_text())['valid']
prompts = read_jsonl(run/'inputs/prompts.local.jsonl')
canonical = read_jsonl(ROOT/'data/prepared/ek2-real-v0.1/canonical/valid.jsonl')
assert summary['scope'] == 'EXPLORATORY_SAME_200_DEVELOPMENT_VALIDATION_NOT_FINAL_TEST'
assert len(rows) == 200 and len({r['segment_id'] for r in rows}) == 200
assert len({r['group_id'] for r in rows}) == 21
assert summary['protocol']['splits'] == {'valid': 200}
assert [(r['segment_id'], r['source'], r['reference']) for r in rows] == [
    (r['segment_id'], r['source'], r['target']) for r in canonical]
refs = [r['reference'] for r in rows]
lexical = {'BLEU': BLEU(tokenize='zh', smooth_method='exp', effective_order=False),
           'chrF': CHRF(char_order=6, word_order=0, beta=2)}
result = {'utc': utc(), 'status': 'PASS', 'records_per_cell': 200, 'cells': 12, 'groups': 21,
    'report_manifest_sha256': sha(report/'analysis-manifest.json'),
    'raw_text_and_hashes': {}, 'recomputed_metrics': {}, 'condition0_reproduction': {},
    'final_test_challenge': 'NOT_USED'}
for arm in 'ABCDEF':
    complete = json.loads((run/f'outputs/{arm}.completion.json').read_text())
    assert complete['status'] == 'COMPLETE'
    verify_file_list(run, complete['outputs'])
    for condition in (0, 1):
        cell = arm+str(condition)
        raw = read_jsonl(run/f'outputs/{cell}.local.jsonl')
        check_result_ids(raw, prompts, cell)
        scored = json.loads((report/f'{cell}.scores.local.json').read_text())
        assert len(scored['scores']) == 200 and all(scored['full_text_scoreable'])
        assert all(math.isfinite(v) for v in scored['scores'])
        assert all(max(n.values()) <= 512 for n in scored['comet_token_lengths'])
        for i, (r, output) in enumerate(zip(rows, raw)):
            assert output['status'] == 'ok' and output['raw_text'].strip()
            assert r[cell] == output['raw_text'].strip()
            assert r[cell+'_COMET'] == scored['scores'][i]
        values = {'COMET': float(np.mean(scored['scores']))}
        values.update({k: metric.corpus_score([r[cell] for r in rows], [refs]).score for k, metric in lexical.items()})
        assert all(abs(value-summary['splits']['valid']['aggregate_metrics'][key][cell]) < 1e-8
                   for key, value in values.items())
        result['recomputed_metrics'][cell] = values
        result['raw_text_and_hashes'][cell] = {'rows': 200, 'output_sha256': sha(run/f'outputs/{cell}.local.jsonl'),
            'full_COMET_scores': 200, 'empty': 0,
            'length_caps': sum(o['stop_reason'] in ('length','max_tokens') for o in raw)}
        if condition == 0:
            if arm in 'AB':
                old = read_jsonl(ROOT/'runs/2026-09-22_valid_ab_01/outputs'/('base.local.jsonl' if arm == 'A' else 'sft.local.jsonl'))
            elif arm in 'CDF':
                training = ROOT/f'runs/2026-09-22_metricx_grpo_{arm.lower()}_01'
                selected = json.loads((training/'outputs/result.json').read_text())['selected_step']
                old = json.loads((training/f'outputs/native_{selected:04d}_valid.local.json').read_text())['rows']
            else:
                old = json.loads((ROOT/'reports/validation-2026-09-22-v2/comparison.local.json').read_text())
                result['condition0_reproduction'][arm] = {'rows': 200,
                    'same_text_as_original': sum(r['raw_text'].strip() == p['deepseek'] for r, p in zip(raw, old)),
                    'moving_alias': True, 'ten_extra_rounds_kept_separate': True}
                continue
            assert [r['segment_id'] for r in raw] == [r['segment_id'] for r in old]
            equal = sum(r['raw_text'] == p['raw_text'] for r, p in zip(raw, old))
            result['condition0_reproduction'][arm] = {'rows': 200, 'same_raw_text': equal}
            # A difference is recorded and investigated, never overwritten/hidden.
            if equal != 200:
                result.setdefault('local_reproduction_differences', []).append(arm)
for name, contrast in summary['splits']['valid']['contrasts'].items():
    left, right = contrast['definition']['left_cell'], contrast['definition']['right_cell']
    for metric, value in contrast['metrics'].items():
        observed = result['recomputed_metrics'][right][metric]-result['recomputed_metrics'][left][metric]
        assert abs(observed-value['delta']) < 1e-8
        assert len(boot[name][metric]) == 2000
        assert np.allclose(np.quantile(boot[name][metric], [.025,.975]), value['paired_group_bootstrap_95_percent'], atol=1e-10)
frozen(run)
write_json(QUEUE/'matrix-independent-audit.json', result)
print(json.dumps({k:v for k,v in result.items() if k not in ('raw_text_and_hashes',)}, ensure_ascii=False))
