#!/usr/bin/env python3
"""Prepare a same-size SFT selection experiment using only original project translations.

Luna's judgments select which pairs to swap; no Luna rewrite becomes a target.
This is a teacher-preference intervention, not a gold-quality corpus.
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import unicodedata

import numpy as np
from transformers import AutoTokenizer

from prepare_real_corpus import prompt_messages
from sft_support import read_jsonl, serialize_data, sha, write_json


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'data/prepared/ek2-real-v0.1'
V2 = ROOT / 'data/prepared/ek2-expanded-sft-v2-lore-ui'
TRIAGE = ROOT / 'reports/data-work-review-v1-20260923/luna-round2'
AUDIT = TRIAGE / 'current-train-32-audit.jsonl'
CONTEXT = TRIAGE / 'source-context-checks.jsonl'
LUNA = ROOT / 'reports/data-work-review-v1-20260923/luna-round1'
MODEL = Path.home() / 'Models/mlx/Qwen3.5-4B-MLX-4bit'
REFERENCE_ORDER = ROOT / 'runs/2026-09-23_sft_expanded_depth32_lore_ui_01/inputs/training_order.json'
BASE_WEIGHT_SHA = '5fb9acd0246866381cf8c5c354c6db1019f6498eec4ccb4f5edcc71ffeacb2db'


def norm(value: str) -> str:
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', value)).strip().casefold()


def verify_manifest(directory: Path) -> None:
    data = json.loads((directory / 'manifest.json').read_text(encoding='utf-8'))
    for record in data['files']:
        path = directory / record['path']
        assert path.is_file() and sha(path) == record['sha256'], path


def write_jsonl(path: Path, records: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as stream:
        for record in records:
            stream.write(json.dumps(record, ensure_ascii=False) + '\n')


def token_metadata(tokenizer, prompt: dict, record: dict) -> dict:
    messages = prompt_messages(record, prompt) + [{'role': 'assistant', 'content': record['target']}]
    settings = prompt['chat_template_kwargs']
    prefix = tokenizer.apply_chat_template(messages[:-1], tokenize=True, return_dict=False,
                                           add_generation_prompt=True, **settings)
    complete = tokenizer.apply_chat_template(messages, tokenize=True, return_dict=False,
                                             add_generation_prompt=False, **settings)
    assert len(complete) <= 1024 and len(complete) > len(prefix) and complete[:len(prefix)] == prefix
    return {'prefix': len(prefix), 'complete': len(complete),
            'supervised': len(complete) - len(prefix), 'prefix_matches': True}


def selection_cost(removed: dict, candidate: dict) -> tuple[int, int, int, int, str]:
    return (0 if removed['module'] == candidate['module'] else 1,
            abs(removed['supervised_tokens_original_target'] - candidate['supervised_tokens_original_target']),
            abs(len(removed['source'].split()) - len(candidate['source'].split())),
            candidate['rank'], candidate['segment_id'])


def choose_replacements(removed: list[dict], candidates: list[dict]) -> dict[str, dict]:
    """Scarce modules first, then closest same-module length; unique candidate groups."""
    available_by_module = Counter(row['module'] for row in candidates)
    ordered = sorted(removed, key=lambda row: (available_by_module[row['module']], row['module'],
                                                row['supervised_tokens_original_target'], row['segment_id']))
    used_ids: set[str] = set()
    used_groups: set[str] = set()
    chosen: dict[str, dict] = {}
    unmatched = []
    for record in ordered:
        options = [row for row in candidates if row['module'] == record['module']
                   and row['segment_id'] not in used_ids and row['leakage_group_id'] not in used_groups]
        if not options:
            unmatched.append(record)
            continue
        best = min(options, key=lambda row: selection_cost(record, row))
        chosen[record['segment_id']] = best
        used_ids.add(best['segment_id'])
        used_groups.add(best['leakage_group_id'])
    for record in unmatched:
        options = [row for row in candidates if row['segment_id'] not in used_ids
                   and row['leakage_group_id'] not in used_groups]
        assert options, record['segment_id']
        best = min(options, key=lambda row: selection_cost(record, row))
        chosen[record['segment_id']] = best
        used_ids.add(best['segment_id'])
        used_groups.add(best['leakage_group_id'])
    assert len(chosen) == len(removed) == len(used_ids) == len(used_groups)
    return chosen


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    assert not out.exists(), 'Use a fresh dataset version'
    verify_manifest(BASE)
    verify_manifest(V2)
    assert sha(MODEL / 'model.safetensors') == BASE_WEIGHT_SHA
    manifest = json.loads((LUNA / 'output-manifest.json').read_text(encoding='utf-8'))
    for name, digest in manifest.items():
        path = ROOT / 'reports/data-work-v1-20260923-attempt03/candidate-queue.jsonl' if name == 'candidate-queue.jsonl' else ROOT / 'reports/data-work-review-v1-20260923/review-decisions.jsonl' if name == 'review-decisions.jsonl' else LUNA / name
        assert sha(path) == digest, path
    triage = read_jsonl(TRIAGE / 'triage.jsonl')
    audit = read_jsonl(AUDIT)
    context = {x['segment_id']: x for x in read_jsonl(CONTEXT)}
    assert len(triage) == 300 and len(audit) == 32
    audit_ids = {x['segment_id'] for x in audit}
    assert len(audit_ids) == len(audit)
    forbidden_context_holds = {'HOLD_FOR_GAME_CONTEXT', 'HOLD_AS_PLAUSIBLE_SHORT_TRANSLATION',
                               'INVALID_LUNA_REASON_AND_PROPOSAL'}
    removal_ids = {x['segment_id'] for x in audit if x['audit_disposition'] == 'clear_issue'
                   and context.get(x['segment_id'], {}).get('disposition') not in forbidden_context_holds}
    assert len(removal_ids) == 21, sorted(removal_ids)
    by_id = {x['segment_id']: x for x in triage}
    assert len(by_id) == len(triage)
    assert all(by_id[i]['lane'] == 'EXISTING_TRAIN_MODEL_FLAGGED' for i in removal_ids)
    old = read_jsonl(V2 / 'canonical/train_sft.jsonl')
    assert len(old) == 6928 and len({x['segment_id'] for x in old}) == len(old)
    old_ids = {x['segment_id'] for x in old}
    old_norms = {norm(x['source']) for x in old}
    annotations = {x['segment_id']: x for x in read_jsonl(BASE / 'annotations.jsonl')}
    candidates = [x for x in triage if x['lane'] == 'RESERVE_MODEL_KEEP_SYNTAX_PASS'
                  and x['segment_id'] not in old_ids and norm(x['source']) not in old_norms
                  and annotations[x['segment_id']]['split'] == 'reserve']
    assert len(candidates) >= len(removal_ids)

    forbidden_rows = [x for split in ('valid', 'test', 'challenge', 'train_grpo')
                      for x in read_jsonl(BASE / f'ids/{split}.jsonl')]
    forbidden_ids = {x['segment_id'] for x in forbidden_rows}
    forbidden_groups = {x['leakage_group_id'] for x in forbidden_rows}
    forbidden_norms = {norm(annotations[i]['source']) for i in forbidden_ids}
    assert not old_ids & forbidden_ids
    assert all(x['segment_id'] not in forbidden_ids and x['leakage_group_id'] not in forbidden_groups
               and norm(x['source']) not in forbidden_norms for x in candidates)
    selected = choose_replacements([by_id[i] for i in removal_ids], candidates)

    tokenizer = AutoTokenizer.from_pretrained(str(MODEL), local_files_only=True, trust_remote_code=False)
    prompt = json.loads((V2 / 'prompt.json').read_text(encoding='utf-8'))
    updated = []
    replacements = []
    for index, original in enumerate(old):
        identity = original['segment_id']
        if identity not in selected:
            updated.append(original)
            continue
        picked = selected[identity]
        replacement = dict(annotations[picked['segment_id']])
        assert replacement['source'] == picked['source']
        assert replacement['target'] == picked['original_project_target']
        replacement.update({'split': 'train_sft', 'original_split': 'reserve',
                            'group_partition': 'train_sft',
                            'luna_selection_pilot': {
                                'role': 'model_kept_project_translation',
                                'review_source': str((LUNA / 'luna-labels-all.jsonl').relative_to(ROOT)),
                                'independent_human_review': False,
                                'model_rewrite_used': False,
                            }})
        replacement['tokens'] = token_metadata(tokenizer, prompt, replacement)
        updated.append(replacement)
        replacements.append({
            'position_zero_based': index, 'removed_segment_id': identity,
            'removed_group_id': original['leakage_group_id'],
            'removed_audit_disposition': 'clear_issue',
            'added_segment_id': replacement['segment_id'],
            'added_group_id': replacement['leakage_group_id'],
            'module_match': original['module'] == replacement['module'],
            'old_supervised_tokens': original['tokens']['supervised'],
            'new_supervised_tokens': replacement['tokens']['supervised'],
        })
    assert len(updated) == len(old) and len(replacements) == len(removal_ids)
    assert len({x['segment_id'] for x in updated}) == len(updated)
    assert all(a == b for a, b in zip(old, updated, strict=True)
               if a['segment_id'] not in removal_ids)
    assert not {x['segment_id'] for x in updated} & forbidden_ids
    assert not {x['leakage_group_id'] for x in updated} & forbidden_groups
    assert not {norm(x['source']) for x in updated} & forbidden_norms
    # The original project references are kept byte-for-byte for every addition.
    assert all(annotations[x['added_segment_id']]['target'] == updated[x['position_zero_based']]['target']
               for x in replacements)

    out.mkdir(parents=True)
    (out / 'canonical').mkdir()
    (out / 'training/sft').mkdir(parents=True)
    (out / 'ids').mkdir()
    write_jsonl(out / 'canonical/train_sft.jsonl', updated)
    for name in ('canonical/valid.jsonl', 'training/sft/valid.jsonl', 'prompt.json'):
        dest = out / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(V2 / name, dest)
    write_jsonl(out / 'training/sft/train.jsonl', [
        {'messages': prompt_messages(row, prompt) + [{'role': 'assistant', 'content': row['target']}]}
        for row in updated])
    write_jsonl(out / 'ids/train_sft.jsonl', [
        {'segment_id': row['segment_id'], 'leakage_group_id': row['leakage_group_id']}
        for row in updated])
    write_json(out / 'replacements.json', {'replacements': replacements,
                                         'selection_source': 'Luna model labels plus narrow source-context audit',
                                         'model_rewrites_used': False, 'human_gold': False})
    old_order = json.loads(REFERENCE_ORDER.read_text(encoding='utf-8'))['ids']
    permutation = np.random.default_rng(42).permutation(len(updated)).tolist()
    new_order = [updated[i]['segment_id'] for i in permutation]
    changed_steps = [i + 1 for i, (before, after) in enumerate(zip(old_order, new_order, strict=True))
                     if before != after]
    assert len(changed_steps) == len(replacements)
    write_json(out / 'matched-order-check.json', {
        'old_order_sha256': sha(REFERENCE_ORDER), 'same_permutation_seed': 42,
        'same_total_steps': 6928, 'changed_step_numbers': changed_steps,
        'unchanged_steps': 6928 - len(changed_steps),
    })
    summary = {
        'created_utc': datetime.now(timezone.utc).isoformat(),
        'status': 'MODEL_GUIDED_SELECTION_PILOT_PREPARED_NOT_TRAINED_NOT_HUMAN_CERTIFIED',
        'base_dataset': str(V2.relative_to(ROOT)),
        'train_rows': len(updated), 'kept_old_rows': len(old) - len(replacements),
        'replaced_old_rows': len(replacements),
        'module_matched_replacements': sum(x['module_match'] for x in replacements),
        'new_groups_added': len({x['added_group_id'] for x in replacements}
                                - {x['leakage_group_id'] for x in old}),
        'old_supervised_tokens': sum(x['tokens']['supervised'] for x in old),
        'new_supervised_tokens': sum(x['tokens']['supervised'] for x in updated),
        'model_rewrites_used': False, 'all_new_targets_original_project': True,
        'same_frozen_validation_and_prompt': True, 'original_train_index_positions_preserved': True,
        'selection_variable': 'swap Luna-flagged current-source-risk pairs for Luna-kept, syntax-safe original project pairs',
        'causal_limit': 'Teacher selection and replacement content/group coverage change together; the candidate has no independent human certification.',
        'final_test_challenge': 'NOT_USED',
        'sources_sha256': {str(path.relative_to(ROOT)): sha(path) for path in (
            TRIAGE / 'triage.jsonl', TRIAGE / 'triage-summary.json', AUDIT, CONTEXT,
            LUNA / 'luna-labels-all.jsonl', V2 / 'manifest.json', BASE / 'manifest.json')},
    }
    write_json(out / 'summary.json', summary)
    frozen = out / 'frozen_code'
    frozen.mkdir()
    for name in ('prepare_luna_selection_pilot.py', 'prepare_real_corpus.py', 'sft_support.py', 'corpus_rules.py'):
        shutil.copyfile(ROOT / 'scripts' / name, frozen / name)
    train_serialized = serialize_data(out, tokenizer, 'train_sft')
    valid_serialized = serialize_data(out, tokenizer, 'valid')
    assert len(train_serialized) == 6928 and len(valid_serialized) == 200
    files = sorted(path for path in out.rglob('*') if path.is_file() and path.name != 'manifest.json')
    write_json(out / 'manifest.json', {
        'dataset_version': out.name, 'status': summary['status'],
        'files': [{'path': path.relative_to(out).as_posix(), 'bytes': path.stat().st_size, 'sha256': sha(path)}
                  for path in files],
        'frozen_parent_manifest_sha256': sha(V2 / 'manifest.json'),
        'frozen_luna_output_manifest_sha256': sha(LUNA / 'output-manifest.json'),
    })
    print(json.dumps({'dataset': str(out.relative_to(ROOT)), 'replacements': len(replacements),
                      'module_matches': summary['module_matched_replacements'],
                      'new_groups_added': summary['new_groups_added'],
                      'changed_training_steps': changed_steps,
                      'manifest_sha256': sha(out / 'manifest.json')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
