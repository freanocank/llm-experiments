#!/usr/bin/env python3
"""Independent CPU audit of continuation and capacity outputs, without rescoring."""
import json
from pathlib import Path

import numpy as np
from sacrebleu.metrics import BLEU, CHRF

from analyze_sft_v2_epochs_20260924 import audit_run
from compare_expanded_candidate import load_report, CONTROL_FIELDS
from sft_support import read_jsonl, sha, utc, write_json

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / 'reports/sft-v2-next-stage-queue-20260924'


def verify_manifest(folder, name='analysis-manifest.json'):
    manifest = json.loads((folder / name).read_text())
    for item in manifest['files']:
        path = (folder / item['path']).resolve()
        if not path.is_relative_to(folder) or sha(path) != item['sha256']:
            raise ValueError('Analysis artifact changed: ' + str(path))


def main():
    run = ROOT / 'runs/2026-09-24_sft_v2_rank16_epochs_01'
    manifest, result, config, logs = audit_run(run)
    report = ROOT / 'reports/sft-v2-rank16-epochs-20260924'
    verify_manifest(report)
    summary = json.loads((report / 'summary.json').read_text())
    rows = json.loads((report / 'comparison.local.json').read_text())
    inputs = json.loads((report / 'full-score-inputs.local.json').read_text())
    if summary['result'] != result or summary['records'] != 200 or len(rows) != 200:
        raise ValueError('Report/run mismatch')
    if summary['sources']['run_manifest_sha256'] != sha(run / 'run-manifest.json'):
        raise ValueError('Report refers to different run')
    control_arm, controls, control_run, control_result, control_summary = load_report(ROOT / config['reference_report'])
    for row, control in zip(rows, controls):
        for key in ['segment_id', 'group_id', 'source', 'reference']:
            if row[key] != control[key]:
                raise ValueError('Comparison identity or full text differs')
        if row['epoch_1p0'] != control[control_arm] or row['epoch_1p0_COMET'] != control[control_arm + '_COMET']:
            raise ValueError('Baseline text/score changed')
        if row['deepseek_original'] != control['deepseek'] or row['deepseek_original_COMET'] != control['deepseek_COMET']:
            raise ValueError('DeepSeek cache changed')
    for step, arm in [(8660, 'epoch_1p25'), (10392, 'epoch_1p5')]:
        raw = read_jsonl(run / f'outputs/step_{step}_translations.local.jsonl')
        scored = json.loads((report / f'{arm}_scores.local.json').read_text())
        if len(raw) != len(scored) or len(scored) != 200:
            raise ValueError('Incomplete scores')
        for r, s, c, inp in zip(raw, scored, rows, inputs[arm]):
            if any(s[k] != v for k, v in r.items()) or c[arm] != r['raw_text'].strip() or c[arm + '_COMET'] != s['COMET']:
                raise ValueError('Raw text or score differs')
            if inp != {'src': c['source'], 'ref': c['reference'], 'mt': c[arm]}:
                raise ValueError('Actual scoring input differs from full text')
    metrics = {'BLEU': BLEU(tokenize='zh', smooth_method='exp', effective_order=False),
               'chrF': CHRF(char_order=6, word_order=0, beta=2)}
    for arm in ['epoch_1p0', 'epoch_1p25', 'epoch_1p5', 'deepseek_original']:
        values = np.array([r[arm + '_COMET'] for r in rows])
        if not np.isfinite(values).all() or abs(float(values.mean()) - summary['aggregate_metrics']['COMET'][arm]) > 1e-12:
            raise ValueError('COMET coverage/mean differs')
        for name, metric in metrics.items():
            value = metric.corpus_score([r[arm] for r in rows], [[r['reference'] for r in rows]]).score
            if abs(value - summary['aggregate_metrics'][name][arm]) > 1e-10:
                raise ValueError('Lexical metric does not reproduce')
    bootstrap = json.loads((report / 'bootstrap_deltas.json').read_text())
    for key, values in bootstrap.items():
        for metric, deltas in values.items():
            if len(deltas) != 2000 or not np.allclose(np.quantile(deltas, [.025, .975]), summary['contrasts'][key][metric]['paired_group_bootstrap_95_percent'], rtol=0, atol=1e-12):
                raise ValueError('Bootstrap interval differs')
    arm32, rows32, run32, result32, summary32 = load_report(ROOT / 'reports/sft-v2-rank32-20260924')
    config16 = json.loads((control_run / 'inputs/config.json').read_text())
    config32 = json.loads((run32 / 'inputs/config.json').read_text())
    for field in CONTROL_FIELDS:
        if config16[field] != config32[field]:
            raise ValueError('Rank capacity control differs: ' + field)
    if (control_result['rank'], result32['rank']) != (16, 32) or config16['last_blocks'] != config32['last_blocks']:
        raise ValueError('Wrong capacity comparison')
    for name in ['training_order.json', 'matched_control.json', 'runtime_source_manifest.json']:
        if sha(control_run / 'inputs' / name) != sha(run32 / 'inputs' / name):
            raise ValueError('Capacity ordering/runtime mismatch')
    paired = ROOT / 'reports/sft-v2-rank32-vs-rank16-20260924'
    verify_manifest(paired, 'manifest.json')
    # Tokenizer-only capacity verification; never invoke neural scorers again.
    from transformers import AutoTokenizer
    tokenizer = AutoTokenizer.from_pretrained(str(Path.home() / 'Models/metrics/xlm-roberta-large-tokenizer'), local_files_only=True)
    maxima = {}
    for arm, population in [(a, rows) for a in ['epoch_1p0', 'epoch_1p25', 'epoch_1p5', 'deepseek_original']] + [(arm32, rows32)]:
        maximum = max(len(tokenizer.encode(r[field], add_special_tokens=True)) for r in population for field in ['source', 'reference', arm])
        if maximum > 512:
            raise ValueError('COMET input exceeds positional capacity')
        maxima[arm] = maximum
    receipt = {'status': 'PASS', 'utc': utc(), 'continuation_new_steps': 3464,
               'continuation_new_supervised_tokens': result['new_supervised_tokens'],
               'parent_steps': 6928, 'two_new_endpoint_records': 400, 'rank32_records': 200,
               'COMET_token_maxima': maxima, 'neural_rescoring': False, 'new_API_calls': 0,
               'final_test_challenge': 'NOT_USED', 'Excel': 'PENDING',
               'sources': {str(p.relative_to(ROOT)): sha(p) for p in [report / 'analysis-manifest.json', ROOT / 'reports/sft-v2-rank32-20260924/analysis-manifest.json', paired / 'manifest.json']}}
    write_json(QUEUE / 'independent-compute-audit.json', receipt)
    print(json.dumps(receipt, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
