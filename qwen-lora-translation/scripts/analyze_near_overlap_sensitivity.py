#!/usr/bin/env python3
"""Descriptive development-set sensitivity after the independent similarity audit."""
import argparse
import json
from pathlib import Path
import shutil

from sacrebleu.metrics import BLEU, CHRF

from compare_expanded_candidate import load_report
from sft_support import sha, utc, write_json


ROOT = Path(__file__).resolve().parents[1]
REPORTS = (
    ROOT / 'reports/sft-expanded-expanded_depth32-20260923',
    ROOT / 'reports/sft-expanded-expanded_depth32_rank16-20260923',
    ROOT / 'reports/sft-expanded-expanded_depth32_lore_ui-20260923',
)
AUDIT = ROOT / 'reports/data-overlap-audit-20260923/results.json'


def flagged_validation_ids(audit):
    ids = {r['holdout_id'] for r in audit['short_source_candidates']['validation']}
    ids.update(r['holdout_id'] for r in audit['same_target_different_source']['validation'])
    for row in audit['source_trigram_near_pairs_cross_split']['0.5']:
        if row['left_split'] == 'validation':
            ids.add(row['left_id'])
        if row['right_split'] == 'validation':
            ids.add(row['right_id'])
    if len(ids) != 5:
        raise ValueError('Similarity audit changed; expected exactly five flagged validation IDs')
    return ids


def score(rows, arm):
    references = [r['reference'] for r in rows]
    outputs = [r[arm] for r in rows]
    comet = [r[arm + '_COMET'] for r in rows]
    if not rows or any(not isinstance(v, float) for v in comet):
        raise ValueError('Missing COMET values')
    return {'records': len(rows), 'COMET': sum(comet) / len(comet),
            'BLEU': BLEU(tokenize='zh', smooth_method='exp', effective_order=False)
                .corpus_score(outputs, [references]).score,
            'chrF': CHRF(char_order=6, word_order=0, beta=2)
                .corpus_score(outputs, [references]).score}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        raise ValueError('Use a new output directory')
    audit = json.loads(AUDIT.read_text())
    flagged = flagged_validation_ids(audit)
    reports = [load_report(path) for path in REPORTS]
    identities = [('segment_id', 'group_id', 'source', 'reference', 'deepseek', 'deepseek_COMET')]
    base_rows = reports[0][1]
    for arm, rows, _, _, summary in reports:
        if len(rows) != 200 or summary['records'] != 200 or summary['groups'] != 21:
            raise ValueError('Incomplete report')
        for first, second in zip(base_rows, rows):
            if any(first[k] != second[k] for k in identities[0]):
                raise ValueError('Validation or DeepSeek cache differs')
    if len({r['segment_id'] for r in base_rows}) != 200 or not flagged <= {r['segment_id'] for r in base_rows}:
        raise ValueError('Frozen validation does not match audit')
    full = {}
    retained = {}
    for arm, rows, _, _, summary in reports:
        full[arm] = score(rows, arm)
        for metric in ('COMET', 'BLEU', 'chrF'):
            if abs(full[arm][metric] - summary['aggregate_metrics'][metric][arm]) > 1e-8:
                raise ValueError('Full-set score does not reproduce sealed report')
        retained[arm] = score([r for r in rows if r['segment_id'] not in flagged], arm)
    full['deepseek_original'] = score(base_rows, 'deepseek')
    retained['deepseek_original'] = score([r for r in base_rows if r['segment_id'] not in flagged], 'deepseek')
    summary = {'utc': utc(), 'scope': 'DESCRIPTIVE_VALIDATION_SENSITIVITY_NOT_MODEL_SELECTION',
               'audit_flagged_ids': sorted(flagged), 'original_records': 200, 'retained_records': 195,
               'full_original_scores': full, 'exclude_audit_flagged_scores': retained,
               'delta_after_exclusion': {arm: {m: retained[arm][m] - full[arm][m]
                   for m in ('COMET', 'BLEU', 'chrF')} for arm in full},
               'source_sha256': {'reports/data-overlap-audit-20260923/results.json': sha(AUDIT),
                   **{str(p.relative_to(ROOT) / 'analysis-manifest.json'):
                       sha(p / 'analysis-manifest.json') for p in REPORTS}},
               'limitations': ['Five rows were flagged by an earlier heuristic audit, not confirmed leakage',
                               'This post hoc 195-row calculation does not replace frozen 200-row scores',
                               'Do not use this subset to choose the winning checkpoint or model',
                               'Repeated development-set inspection; final test/challenge untouched']}
    flagged_rows = []
    by_arm = {arm: {r['segment_id']: r for r in rows} for arm, rows, *_ in reports}
    for row in base_rows:
        if row['segment_id'] not in flagged:
            continue
        record = {k: row[k] for k in ('segment_id', 'group_id', 'source', 'reference', 'deepseek', 'deepseek_COMET')}
        for arm in by_arm:
            source = by_arm[arm][row['segment_id']]
            record[arm] = source[arm]
            record[arm + '_COMET'] = source[arm + '_COMET']
        flagged_rows.append(record)
    output.mkdir(parents=True)
    write_json(output / 'summary.json', summary)
    write_json(output / 'flagged_comparison.local.json', flagged_rows)
    shutil.copyfile(__file__, output / Path(__file__).name)
    write_json(output / 'manifest.json', {'files': [
        {'path': p.name, 'sha256': sha(p)} for p in sorted(output.iterdir()) if p.is_file()]})
    print(json.dumps({'original_records': 200, 'retained_records': 195,
                      'full': full, 'retained': retained}, ensure_ascii=False))


if __name__ == '__main__':
    main()
