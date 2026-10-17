#!/usr/bin/env python3
"""Freeze assistant review and an untrained, same-size EK2 curation pilot.

The pilot replaces seven risky v2 answers with seven text-reviewed real reserve
pairs from new leakage groups, and fixes one repeated Chinese character. It is
not an official project translation review or a model-quality result.
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import sys
import unicodedata
import re

from transformers import AutoTokenizer

from prepare_real_corpus import prompt_messages
from sft_support import read_jsonl, serialize_data, sha, write_json


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'data/prepared/ek2-real-v0.1'
V2 = ROOT / 'data/prepared/ek2-expanded-sft-v2-lore-ui'
QUEUE = ROOT / 'reports/data-work-v1-20260923-attempt03'
DECISIONS = ROOT / 'reports/data-work-review-v1-20260923/assistant-decisions.json'
MODEL = Path.home() / 'Models/mlx/Qwen3.5-4B-MLX-4bit'
NOVEL_ACCEPTED = [
    'EK2-444797a535967cb3e4ad', 'EK2-77a258b90530e548c81d',
    'EK2-5a66d29d677913d2272a', 'EK2-f526094fbf023b12c27e',
    'EK2-9d2762b9ad8edb4ad662', 'EK2-4d37038e322589e64a11',
    'EK2-0d73952db22cc3e8b453',
]


def norm(value: str) -> str:
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', value)).strip().casefold()


def write_jsonl(path: Path, records: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as stream:
        for record in records:
            stream.write(json.dumps(record, ensure_ascii=False) + '\n')


def token_metadata(tokenizer, prompt, record: dict) -> dict:
    messages = prompt_messages(record, prompt) + [{'role': 'assistant', 'content': record['target']}]
    kw = prompt['chat_template_kwargs']
    prefix = tokenizer.apply_chat_template(messages[:-1], tokenize=True, return_dict=False,
                                           add_generation_prompt=True, **kw)
    full = tokenizer.apply_chat_template(messages, tokenize=True, return_dict=False,
                                         add_generation_prompt=False, **kw)
    if full[:len(prefix)] != prefix or len(full) <= len(prefix) or len(full) > 1024:
        raise ValueError(f'Tokenization invalid for {record["segment_id"]}')
    return {'prefix': len(prefix), 'complete': len(full),
            'supervised': len(full) - len(prefix), 'prefix_matches': True}


def verify_package_manifest(directory: Path) -> None:
    manifest = json.loads((directory / 'manifest.json').read_text())
    for item in manifest['files']:
        p = directory / item['path']
        if not p.is_file() or sha(p) != item['sha256']:
            raise ValueError(f'Frozen package changed: {p}')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset-output', type=Path, required=True)
    args = parser.parse_args()
    out = args.dataset_output.resolve()
    if out.exists():
        raise ValueError('Use a fresh dataset version')
    review = DECISIONS.parent
    if (review / 'review-decisions.jsonl').exists():
        raise ValueError('Review output already exists; use a new reviewed version')
    verify_package_manifest(BASE)
    verify_package_manifest(V2)
    if sha(MODEL / 'model.safetensors') != '5fb9acd0246866381cf8c5c354c6db1019f6498eec4ccb4f5edcc71ffeacb2db':
        raise ValueError('Selected model changed')
    queue = read_jsonl(QUEUE / 'candidate-queue.jsonl')
    context = {x['segment_id']: x for x in read_jsonl(QUEUE / 'source-context.jsonl')}
    raw = json.loads(DECISIONS.read_text())
    by_id = {x['segment_id']: x for x in raw['decisions']}
    if len(queue) != 300 or len(by_id) != len(raw['decisions']) or set(by_id) - {x['segment_id'] for x in queue}:
        raise ValueError('Assistant decisions are not unique queue IDs')
    allowed = {'keep', 'exclude', 'correct_with_evidence', 'needs_game_context', 'source_revision_uncertain'}
    for record in raw['decisions']:
        if record['review_decision'] not in allowed or not record.get('review_reason'):
            raise ValueError('Invalid review decision')
    reviewed = []
    for row in queue:
        decision = by_id.get(row['segment_id'])
        detail = decision or {'review_decision': 'PENDING_SEMANTIC_REVIEW',
                              'review_reason': '未逐条核对，自动风险标签不是质量结论',
                              'review_confidence': None}
        reviewed.append({**row, **detail,
                         'source_context_evidence': context[row['segment_id']]['literal_script_references'],
                         'independent_human_review': False,
                         'pilot_selected': row['segment_id'] in NOVEL_ACCEPTED})
    review_counts = Counter(x['review_decision'] for x in reviewed)
    old = read_jsonl(V2 / 'canonical/train_sft.jsonl')
    old_ids = {x['segment_id'] for x in old}
    removal = {x['segment_id'] for x in reviewed
               if x['segment_id'] in old_ids and x['review_decision'] in ('exclude', 'source_revision_uncertain')}
    if len(removal) != 7 or len(NOVEL_ACCEPTED) != 7:
        raise ValueError('Pilot replacement count changed')
    if any(by_id[i]['review_decision'] != 'keep' or i in old_ids for i in NOVEL_ACCEPTED):
        raise ValueError('Pilot additions not assistant-reviewed reserve rows')
    all_rows = {x['segment_id']: x for x in read_jsonl(BASE / 'annotations.jsonl')}
    old_groups = {x['leakage_group_id'] for x in old}
    additions = [all_rows[i] for i in NOVEL_ACCEPTED]
    if any(x['split'] != 'reserve' or x['leakage_group_id'] in old_groups for x in additions):
        raise ValueError('Pilot addition is not from a novel reserve group')
    if len({x['leakage_group_id'] for x in additions}) != 7:
        raise ValueError('Pilot additions share leakage group')
    forbidden_ids, forbidden_groups = set(), set()
    for split in ('valid', 'test', 'challenge', 'train_grpo'):
        for identity in read_jsonl(BASE / f'ids/{split}.jsonl'):
            forbidden_ids.add(identity['segment_id'])
            forbidden_groups.add(identity['leakage_group_id'])
    if {x['segment_id'] for x in additions} & forbidden_ids or {x['leakage_group_id'] for x in additions} & forbidden_groups:
        raise ValueError('Pilot addition overlaps holdout or GRPO')
    forbidden_sources = {norm(all_rows[i]['source']) for i in forbidden_ids}
    if {norm(x['source']) for x in additions} & forbidden_sources:
        raise ValueError('Pilot addition reuses forbidden source')
    # Keep all unchanged records at their old array positions, preserving the
    # old seed-42 permutation indices. Only seven training steps change IDs.
    tokenizer = AutoTokenizer.from_pretrained(str(MODEL), local_files_only=True, trust_remote_code=False)
    prompt = json.loads((V2 / 'prompt.json').read_text())
    replacements = []
    replacement_iter = iter(additions)
    updated = []
    correction_id = 'EK2-a91161df91eec32444b1'
    for index, original in enumerate(old):
        record = dict(original)
        if record['segment_id'] in removal:
            new = next(replacement_iter)
            record = {**new, 'split': 'train_sft', 'original_split': 'reserve',
                      'group_partition': 'train_sft',
                      'data_work_v1': {'decision': 'keep', 'review_source': str(DECISIONS.relative_to(ROOT)),
                                       'original_qe_status': 'qe_suspected_error_tail',
                                       'independent_human_review': False}}
            replacements.append({'position_zero_based': index,
                                 'removed_segment_id': original['segment_id'],
                                 'added_segment_id': record['segment_id'],
                                 'added_group_id': record['leakage_group_id']})
        if record['segment_id'] == correction_id:
            record['target'] = by_id[correction_id]['candidate_target']
            record['data_work_v1'] = {'decision': 'correct_with_evidence',
                                      'original_target': original['target'],
                                      'review_source': str(DECISIONS.relative_to(ROOT)),
                                      'independent_human_review': False}
        if record['segment_id'] != original['segment_id'] or record['segment_id'] == correction_id:
            record['tokens'] = token_metadata(tokenizer, prompt, record)
        updated.append(record)
    if len(replacements) != 7 or len(updated) != 6928 or len({x['segment_id'] for x in updated}) != 6928:
        raise ValueError('Pilot cardinality or uniqueness changed')
    if {x['leakage_group_id'] for x in updated} & forbidden_groups or {norm(x['source']) for x in updated} & forbidden_sources:
        raise ValueError('Pilot holdout overlap')
    if next(replacement_iter, None) is not None:
        raise ValueError('Unused pilot replacement')
    # Freeze the reviewed queue independently of the new data package.
    write_jsonl(review / 'review-decisions.jsonl', reviewed)
    write_json(review / 'review-summary.json', {
        'created_utc': datetime.now(timezone.utc).isoformat(),
        'scope': 'assistant first-pass text and source-script review; not independent human certification',
        'candidate_count': len(reviewed), 'decision_counts': dict(review_counts),
        'pilot_removal_ids': sorted(removal), 'pilot_addition_ids': NOVEL_ACCEPTED,
        'pilot_target_correction_id': correction_id,
        'unreviewed_count': review_counts['PENDING_SEMANTIC_REVIEW'],
        'source_queue_sha256': sha(QUEUE / 'candidate-queue.jsonl'),
        'source_context_sha256': sha(QUEUE / 'source-context.jsonl'),
        'assistant_decisions_sha256': sha(DECISIONS),
        'limits': ['Unreviewed queue rows do not enter the pilot.',
                   'Assistant keep/exclude decisions are candidate curation, not project approval.',
                   'Seven replacements and one typo correction form one combined data intervention.'],
    })
    out.mkdir(parents=True)
    (out / 'canonical').mkdir()
    (out / 'training/sft').mkdir(parents=True)
    (out / 'ids').mkdir()
    write_jsonl(out / 'canonical/train_sft.jsonl', updated)
    shutil.copyfile(V2 / 'canonical/valid.jsonl', out / 'canonical/valid.jsonl')
    shutil.copyfile(V2 / 'training/sft/valid.jsonl', out / 'training/sft/valid.jsonl')
    shutil.copyfile(V2 / 'prompt.json', out / 'prompt.json')
    write_jsonl(out / 'training/sft/train.jsonl', [
        {'messages': prompt_messages(row, prompt) + [{'role': 'assistant', 'content': row['target']}]}
        for row in updated
    ])
    write_jsonl(out / 'ids/train_sft.jsonl', [
        {'segment_id': x['segment_id'], 'leakage_group_id': x['leakage_group_id']} for x in updated])
    write_json(out / 'replacements.json', {'replacements': replacements,
                                           'target_correction_id': correction_id,
                                           'old_train_count': len(old), 'new_train_count': len(updated),
                                           'old_supervised_tokens': sum(x['tokens']['supervised'] for x in old),
                                           'new_supervised_tokens': sum(x['tokens']['supervised'] for x in updated),
                                           'assistant_review_only': True})
    write_json(out / 'summary.json', {
        'created_utc': datetime.now(timezone.utc).isoformat(),
        'status': 'CURATED_PILOT_PREPARED_NOT_TRAINED_NOT_HUMAN_CERTIFIED',
        'base_dataset': str(V2.relative_to(ROOT)), 'train_rows': 6928,
        'kept_old_rows': 6921, 'replaced_old_rows': 7,
        'novel_reserve_groups_added': 7, 'target_typo_corrections': 1,
        'same_frozen_validation_and_prompt': True,
        'original_train_index_positions_preserved': True,
        'data_intervention': 'seven quality-risk removals + seven new-group reserve replacements + one typo correction',
        'causal_limit': 'quality correction and group coverage are combined; a later result cannot isolate either alone',
        'review_source': str(DECISIONS.relative_to(ROOT)),
        'independent_human_review': False,
        'final_test_challenge': 'NOT_USED',
    })
    frozen = out / 'frozen_code'
    frozen.mkdir()
    for name in ('finalize_data_work_v1.py', 'build_data_work_v1.py', 'prepare_real_corpus.py', 'sft_support.py', 'corpus_rules.py'):
        shutil.copyfile(ROOT / 'scripts' / name, frozen / name)
    # Full tokenization/read-back tests the actual model-facing JSONL, not just
    # syntactic JSON validity. This loads only tokenizer files, not model weights.
    train_serialized = serialize_data(out, tokenizer, 'train_sft')
    valid_serialized = serialize_data(out, tokenizer, 'valid')
    if len(train_serialized) != 6928 or len(valid_serialized) != 200:
        raise ValueError('Model-facing readback count mismatch')
    old_order = json.loads((ROOT / 'runs/2026-09-23_sft_expanded_depth32_lore_ui_01/inputs/training_order.json').read_text())['ids']
    import numpy as np
    permutation = np.random.default_rng(42).permutation(len(updated)).tolist()
    new_order = [updated[i]['segment_id'] for i in permutation]
    changed_steps = [i + 1 for i, (a, b) in enumerate(zip(old_order, new_order)) if a != b]
    if len(changed_steps) != 7:
        raise ValueError('Matched training-order preservation failed')
    write_json(out / 'matched-order-check.json', {
        'old_order_sha256': sha(ROOT / 'runs/2026-09-23_sft_expanded_depth32_lore_ui_01/inputs/training_order.json'),
        'same_permutation_seed': 42, 'same_total_steps': 6928,
        'changed_step_numbers': changed_steps, 'unchanged_steps': 6921,
    })
    files = [p for p in out.rglob('*') if p.is_file() and p.name != 'manifest.json']
    write_json(out / 'manifest.json', {
        'dataset_version': out.name,
        'status': 'CURATED_PILOT_PREPARED_NOT_TRAINED_NOT_HUMAN_CERTIFIED',
        'files': [{'path': p.relative_to(out).as_posix(), 'bytes': p.stat().st_size, 'sha256': sha(p)}
                  for p in sorted(files)],
        'frozen_parent_manifest_sha256': sha(V2 / 'manifest.json'),
        'assistant_decisions_sha256': sha(DECISIONS),
    })
    print(json.dumps({'review_counts': dict(review_counts), 'pilot_rows': len(updated),
                      'replacements': len(replacements), 'changed_training_steps': changed_steps,
                      'pilot_manifest_sha256': sha(out / 'manifest.json')}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
