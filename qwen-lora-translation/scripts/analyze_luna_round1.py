#!/usr/bin/env python3
"""Audit Luna's first-pass labels as triage signals, without changing training data."""

from __future__ import annotations

from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re
import unicodedata

from merge_luna_review_v1 import format_risk


ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / 'reports/data-work-v1-20260923-attempt03/candidate-queue.jsonl'
REVIEW = ROOT / 'reports/data-work-review-v1-20260923/review-decisions.jsonl'
LUNA_DIR = ROOT / 'reports/data-work-review-v1-20260923/luna-round1'
LUNA = LUNA_DIR / 'luna-labels-all.jsonl'
V2 = ROOT / 'data/prepared/ek2-expanded-sft-v2-lore-ui'
BASE = ROOT / 'data/prepared/ek2-real-v0.1'
OUTPUT = ROOT / 'reports/data-work-review-v1-20260923/luna-round2'


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(path: Path) -> list[dict]:
    with path.open(encoding='utf-8') as stream:
        return [json.loads(line) for line in stream if line.strip()]


def norm(value: str) -> str:
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', value)).strip().casefold()


def put(path: Path, content: str) -> None:
    if path.exists():
        assert path.read_bytes() == content.encode('utf-8'), f'Existing result differs: {path}'
    else:
        path.write_text(content, encoding='utf-8')


def main() -> None:
    frozen = json.loads((LUNA_DIR / 'output-manifest.json').read_text(encoding='utf-8'))
    for name, digest in frozen.items():
        path = QUEUE if name == 'candidate-queue.jsonl' else REVIEW if name == 'review-decisions.jsonl' else LUNA_DIR / name
        assert sha(path) == digest, path
    for directory in (V2, BASE):
        manifest = json.loads((directory / 'manifest.json').read_text(encoding='utf-8'))
        for item in manifest['files']:
            path = directory / item['path']
            assert sha(path) == item['sha256'], path

    queue = rows(QUEUE)
    luna = rows(LUNA)
    review = rows(REVIEW)
    v2 = rows(V2 / 'canonical/train_sft.jsonl')
    assert len(queue) == len(luna) == len(review) == 300 and len(v2) == 6928
    assert [x['segment_id'] for x in queue] == [x['segment_id'] for x in luna] == [x['segment_id'] for x in review]
    assert len({x['segment_id'] for x in queue}) == 300
    train_ids = {x['segment_id'] for x in v2}
    assert len(train_ids) == len(v2)
    train_groups = {x['leakage_group_id'] for x in v2}

    forbidden = [x for split in ('valid', 'test', 'challenge', 'train_grpo')
                 for x in rows(BASE / f'ids/{split}.jsonl')]
    forbidden_ids = {x['segment_id'] for x in forbidden}
    forbidden_groups = {x['leakage_group_id'] for x in forbidden}
    annotations = {x['segment_id']: x for x in rows(BASE / 'annotations.jsonl')}
    forbidden_sources = {norm(annotations[x]['source']) for x in forbidden_ids}
    assert not train_ids & forbidden_ids
    assert not train_groups & forbidden_groups
    assert all(x['segment_id'] not in forbidden_ids and x['leakage_group_id'] not in forbidden_groups
               and norm(x['source']) not in forbidden_sources for x in queue)

    joined = []
    for source, teacher, prior in zip(queue, luna, review, strict=True):
        identity = source['segment_id']
        assert identity in annotations
        assert source['source'] == annotations[identity]['source']
        assert source['original_target'] == annotations[identity]['target']
        assert source['leakage_group_id'] == annotations[identity]['leakage_group_id']
        assert source['source_hash_match'] and source['source_line_match']
        old_flags = format_risk(source['source'], source['original_target'])
        model_flags = sorted({flag for assessment in teacher['luna_assessments']
                              for flag in assessment['format_risks_if_proposal_used']})
        member = identity in train_ids
        label = teacher['luna_label']
        if member and label != 'keep':
            lane = 'EXISTING_TRAIN_MODEL_FLAGGED'
        elif member:
            lane = 'EXISTING_TRAIN_MODEL_KEEP'
        elif label == 'keep' and not old_flags:
            lane = 'RESERVE_MODEL_KEEP_SYNTAX_PASS'
        elif label == 'keep':
            lane = 'RESERVE_MODEL_KEEP_SYNTAX_FLAG'
        else:
            lane = 'RESERVE_MODEL_FLAGGED'
        joined.append({
            'segment_id': identity, 'rank': source['rank'], 'lane': lane,
            'tier': source['tier'], 'module': source['module'],
            'leakage_group_id': source['leakage_group_id'], 'in_v2_training': member,
            'source': source['source'], 'original_project_target': source['original_target'],
            'luna_label': label, 'luna_reasons': [x['reason_zh'] for x in teacher['luna_assessments']],
            'luna_confidence': [x['confidence'] for x in teacher['luna_assessments']],
            'luna_control_unanimous': teacher['unanimous'],
            'luna_proposal_format_flags': model_flags,
            'original_project_target_format_flags': old_flags,
            'prior_assistant_label': prior['review_decision'],
            'prior_assistant_reason': prior.get('review_reason'),
            'project_human_certified': False,
            'model_proposal_train_ready': False,
            'source_file': source['source_file'], 'source_line': source['source_line'],
            'target_file': source['target_file'], 'target_line': source['target_line'],
            'source_english_snapshot_matches': True,
            'same_train_group_already_seen': source['leakage_group_id'] in train_groups,
            'supervised_tokens_original_target': annotations[identity]['tokens']['supervised'],
        })
    by_lane = Counter(x['lane'] for x in joined)
    checked = [x for x in joined if x['prior_assistant_label'] != 'PENDING_SEMANTIC_REVIEW']
    flagged_train = [x for x in joined if x['lane'] == 'EXISTING_TRAIN_MODEL_FLAGGED']
    candidates = [x for x in joined if x['lane'] == 'RESERVE_MODEL_KEEP_SYNTAX_PASS']
    summary = {
        'status': 'TRIAGE_ONLY_NOT_A_TRAINING_DATASET',
        'candidate_rows': len(joined), 'v2_train_rows': len(v2),
        'lanes': dict(sorted(by_lane.items())),
        'prior_assistant_checked': len(checked),
        'assistant_luna_exact_label_agreement': sum(x['prior_assistant_label'] == x['luna_label'] for x in checked),
        'existing_train_model_flagged': len(flagged_train),
        'existing_train_model_flagged_by_module': dict(sorted(Counter(x['module'] for x in flagged_train).items())),
        'reserve_model_keep_syntax_pass': len(candidates),
        'reserve_model_keep_syntax_pass_distinct_groups': len({x['leakage_group_id'] for x in candidates}),
        'reserve_model_keep_syntax_pass_new_to_v2_groups': len({x['leakage_group_id'] for x in candidates if not x['same_train_group_already_seen']}),
        'holdout_id_group_normalized_source_overlap': 0,
        'not_independent_human_truth': True,
        'no_luna_rewrites_used': True,
        'training_not_started': True,
        'input_sha256': {str(path.relative_to(ROOT)): sha(path) for path in
                         (QUEUE, REVIEW, LUNA, LUNA_DIR / 'output-manifest.json',
                          V2 / 'manifest.json', BASE / 'manifest.json')},
    }
    OUTPUT.mkdir(parents=True, exist_ok=True)
    put(OUTPUT / 'triage.jsonl', ''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in joined))
    for name, selected in (('existing-train-flagged.tsv', flagged_train),
                           ('reserve-keep-syntax-pass.tsv', candidates)):
        # TSV is for direct Excel inspection; the JSONL retains full provenance.
        fields = ['segment_id', 'rank', 'module', 'luna_label', 'prior_assistant_label',
                  'source', 'original_project_target', 'luna_reasons',
                  'luna_proposal_format_flags', 'original_project_target_format_flags',
                  'same_train_group_already_seen', 'supervised_tokens_original_target']
        import io
        output = io.StringIO()
        writer = csv.DictWriter(output, fields, dialect='excel-tab', extrasaction='ignore')
        writer.writeheader()
        for row in selected:
            writer.writerow({**row, 'luna_reasons': ' | '.join(row['luna_reasons']),
                             'luna_proposal_format_flags': ', '.join(row['luna_proposal_format_flags']),
                             'original_project_target_format_flags': ', '.join(row['original_project_target_format_flags'])})
        put(OUTPUT / name, output.getvalue())
    put(OUTPUT / 'triage-summary.json', json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({key: value for key, value in summary.items() if key != 'input_sha256'}, ensure_ascii=False))


if __name__ == '__main__':
    main()
