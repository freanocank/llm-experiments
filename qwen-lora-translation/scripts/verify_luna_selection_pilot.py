#!/usr/bin/env python3
"""Independent read-only audit of a same-size Luna selection pilot."""

from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import unicodedata

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / 'data/prepared/ek2-expanded-sft-v2-lore-ui'
BASE = ROOT / 'data/prepared/ek2-real-v0.1'
PILOT = ROOT / 'data/prepared/ek2-sft-v4-luna-selection-pilot-attempt02-20260923'
TRIAGE = ROOT / 'reports/data-work-review-v1-20260923/luna-round2'
LUNA = ROOT / 'reports/data-work-review-v1-20260923/luna-round1'
OLD_ORDER = ROOT / 'runs/2026-09-23_sft_expanded_depth32_lore_ui_01/inputs/training_order.json'


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(path: Path) -> list[dict]:
    with path.open(encoding='utf-8') as stream:
        return [json.loads(line) for line in stream if line.strip()]


def norm(value: str) -> str:
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', value)).strip().casefold()


def verify_manifest(directory: Path) -> dict:
    manifest = json.loads((directory / 'manifest.json').read_text(encoding='utf-8'))
    for item in manifest['files']:
        path = directory / item['path']
        assert path.is_file() and path.stat().st_size == item['bytes'] and sha(path) == item['sha256'], path
    return manifest


def main() -> None:
    parent_manifest = verify_manifest(V2)
    verify_manifest(BASE)
    pilot_manifest = verify_manifest(PILOT)
    assert pilot_manifest['frozen_parent_manifest_sha256'] == sha(V2 / 'manifest.json')
    assert pilot_manifest['frozen_luna_output_manifest_sha256'] == sha(LUNA / 'output-manifest.json')
    summary = json.loads((PILOT / 'summary.json').read_text(encoding='utf-8'))
    for relative, digest in summary['sources_sha256'].items():
        assert sha(ROOT / relative) == digest, relative
    old = rows(V2 / 'canonical/train_sft.jsonl')
    new = rows(PILOT / 'canonical/train_sft.jsonl')
    training = rows(PILOT / 'training/sft/train.jsonl')
    identities = rows(PILOT / 'ids/train_sft.jsonl')
    replacements = json.loads((PILOT / 'replacements.json').read_text(encoding='utf-8'))['replacements']
    assert len(old) == len(new) == len(training) == len(identities) == 6928
    assert len(replacements) == summary['replaced_old_rows'] == 20
    assert len({x['segment_id'] for x in new}) == len(new)
    by_position = {x['position_zero_based']: x for x in replacements}
    assert len(by_position) == len(replacements)
    original_annotations = {x['segment_id']: x for x in rows(BASE / 'annotations.jsonl')}
    audit = {x['segment_id']: x for x in rows(TRIAGE / 'current-train-32-audit.jsonl')}
    context = {x['segment_id']: x for x in rows(TRIAGE / 'source-context-checks-v2.jsonl')}
    labels = {x['segment_id']: x for x in rows(LUNA / 'luna-labels-all.jsonl')}
    kept = 0
    for index, (before, after, model_record, identity) in enumerate(zip(old, new, training, identities, strict=True)):
        assert identity == {'segment_id': after['segment_id'], 'leakage_group_id': after['leakage_group_id']}
        messages = model_record['messages']
        assert [message['role'] for message in messages] == ['system', 'user', 'assistant']
        assert messages[-1]['content'] == after['target']
        assert after['source'] in messages[1]['content']
        assert after['tokens']['complete'] <= 1024 and after['tokens']['prefix_matches']
        if index not in by_position:
            assert before == after
            kept += 1
            continue
        proposal = by_position[index]
        assert before['segment_id'] == proposal['removed_segment_id']
        assert after['segment_id'] == proposal['added_segment_id']
        assert before['module'] == after['module'] and proposal['module_match']
        assert audit[before['segment_id']]['audit_disposition'] == 'clear_issue'
        assert context.get(before['segment_id'], {}).get('disposition') not in {
            'HOLD_FOR_GAME_CONTEXT', 'HOLD_AS_PLAUSIBLE_SHORT_TRANSLATION',
            'HOLD_AS_PLAUSIBLE_STYLE', 'INVALID_LUNA_REASON_AND_PROPOSAL'}
        assert labels[after['segment_id']]['luna_label'] == 'keep'
        assert after['target'] == original_annotations[after['segment_id']]['target']
        assert after['source'] == original_annotations[after['segment_id']]['source']
        assert after['luna_selection_pilot']['model_rewrite_used'] is False
        assert before['tokens']['supervised'] == proposal['old_supervised_tokens']
        assert after['tokens']['supervised'] == proposal['new_supervised_tokens']
    assert kept == summary['kept_old_rows'] == 6908
    assert summary['model_rewrites_used'] is False and summary['all_new_targets_original_project']
    assert sum(x['tokens']['supervised'] for x in old) == summary['old_supervised_tokens']
    assert sum(x['tokens']['supervised'] for x in new) == summary['new_supervised_tokens']
    assert len({x['added_group_id'] for x in replacements}) == len(replacements)
    assert summary['module_matched_replacements'] == len(replacements)
    assert summary['new_groups_added'] == len({x['added_group_id'] for x in replacements}
                                             - {x['leakage_group_id'] for x in old})
    assert (PILOT / 'prompt.json').read_bytes() == (V2 / 'prompt.json').read_bytes()
    for name in ('canonical/valid.jsonl', 'training/sft/valid.jsonl'):
        assert (PILOT / name).read_bytes() == (V2 / name).read_bytes()

    forbidden = [x for split in ('valid', 'test', 'challenge', 'train_grpo')
                 for x in rows(BASE / f'ids/{split}.jsonl')]
    forbidden_ids = {x['segment_id'] for x in forbidden}
    forbidden_groups = {x['leakage_group_id'] for x in forbidden}
    forbidden_sources = {norm(original_annotations[x]['source']) for x in forbidden_ids}
    assert not {x['segment_id'] for x in new} & forbidden_ids
    assert not {x['leakage_group_id'] for x in new} & forbidden_groups
    assert not {norm(x['source']) for x in new} & forbidden_sources
    old_order = json.loads(OLD_ORDER.read_text(encoding='utf-8'))['ids']
    permutation = np.random.default_rng(42).permutation(len(new)).tolist()
    expected_changed = [step + 1 for step, index in enumerate(permutation)
                        if old_order[step] != new[index]['segment_id']]
    order_receipt = json.loads((PILOT / 'matched-order-check.json').read_text(encoding='utf-8'))
    assert expected_changed == order_receipt['changed_step_numbers']
    assert len(expected_changed) == len(replacements)
    assert order_receipt['old_order_sha256'] == sha(OLD_ORDER)
    receipt = {
        'status': 'PASS_MODEL_GUIDED_PILOT_READ_ONLY_AUDIT',
        'package_manifest_sha256': sha(PILOT / 'manifest.json'),
        'checked_package_files': len(pilot_manifest['files']),
        'train_rows': len(new), 'unchanged_records': kept,
        'replacements': len(replacements), 'module_matches': len(replacements),
        'original_project_targets_only': True, 'luna_rewrites_used': False,
        'frozen_validation_and_prompt_byte_identical': True,
        'heldout_id_group_normalized_source_overlap': 0,
        'changed_training_step_count': len(expected_changed),
        'human_gold': False, 'trained': False,
    }
    report = TRIAGE / 'pilot-attempt02-independent-audit.json'
    report.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(receipt, ensure_ascii=False))


if __name__ == '__main__':
    main()
