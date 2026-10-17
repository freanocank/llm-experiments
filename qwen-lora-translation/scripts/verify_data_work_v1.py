"""Read-only independent checks for the EK2 data-work v1 pilot."""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'data/prepared/ek2-real-v0.1'
V2 = ROOT / 'data/prepared/ek2-expanded-sft-v2-lore-ui'
V3 = ROOT / 'data/prepared/ek2-sft-v3-curated-pilot-20260923'
QUEUE = ROOT / 'reports/data-work-v1-20260923-attempt03'
REVIEW = ROOT / 'reports/data-work-review-v1-20260923'


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as source:
        for chunk in iter(lambda: source.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding='utf-8') as source:
        return [json.loads(line) for line in source if line.strip()]


def normalized(value: str) -> str:
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', value)).strip().casefold()


def verify_manifest(folder: Path, data: dict) -> int:
    count = 0
    entries = data['files']
    if isinstance(entries, dict):
        entries = [{'path': path, **meta} for path, meta in entries.items()]
    for entry in entries:
        file = folder / entry['path']
        assert file.stat().st_size == entry['bytes'], file
        assert sha(file) == entry['sha256'], file
        count += 1
    return count


def main() -> None:
    input_manifest = json.loads((QUEUE / 'input-manifest.json').read_text())
    for item in input_manifest['inputs'].values():
        assert sha(ROOT / item['path']) == item['sha256'], item['path']
    assert sha(ROOT / 'scripts/build_data_work_v1.py') == input_manifest['runner_sha256']
    output_manifest = json.loads((QUEUE / 'output-manifest.json').read_text())
    queue_files = verify_manifest(QUEUE, output_manifest)
    v3_manifest = json.loads((V3 / 'manifest.json').read_text())
    v3_files = verify_manifest(V3, v3_manifest)
    assert sha(V2 / 'manifest.json') == v3_manifest['frozen_parent_manifest_sha256']
    assert sha(REVIEW / 'assistant-decisions.json') == v3_manifest['assistant_decisions_sha256']

    candidates = read_jsonl(QUEUE / 'candidate-queue.jsonl')
    decisions = read_jsonl(REVIEW / 'review-decisions.jsonl')
    contexts = read_jsonl(QUEUE / 'source-context.jsonl')
    summary = json.loads((REVIEW / 'review-summary.json').read_text())
    assert len(candidates) == len(decisions) == len(contexts) == 300
    assert [r['segment_id'] for r in candidates] == [r['segment_id'] for r in decisions]
    assert [r['segment_id'] for r in candidates] == [r['segment_id'] for r in contexts]
    assert len({r['segment_id'] for r in candidates}) == 300
    assert dict(Counter(r['review_decision'] for r in decisions)) == summary['decision_counts']
    assert sum(r['review_decision'] != 'PENDING_SEMANTIC_REVIEW' for r in decisions) == 39
    assert all(r['source_hash_match'] and r['source_line_match'] for r in candidates)

    v2 = read_jsonl(V2 / 'canonical/train_sft.jsonl')
    v3 = read_jsonl(V3 / 'canonical/train_sft.jsonl')
    v2_ids = read_jsonl(V2 / 'ids/train_sft.jsonl')
    v3_ids = read_jsonl(V3 / 'ids/train_sft.jsonl')
    replacements = json.loads((V3 / 'replacements.json').read_text())
    assert len(v2) == len(v3) == len(v2_ids) == len(v3_ids) == 6928
    assert [x['segment_id'] for x in v2] == [x['segment_id'] for x in v2_ids]
    assert [x['segment_id'] for x in v3] == [x['segment_id'] for x in v3_ids]
    assert len({x['segment_id'] for x in v3}) == len(v3)
    by_pos = {x['position_zero_based']: x for x in replacements['replacements']}
    assert len(by_pos) == 7
    correction = replacements['target_correction_id']
    assert sum(x['segment_id'] == correction for x in v2) == 1
    changed_target = 0
    for index, (old, new) in enumerate(zip(v2, v3, strict=True)):
        if index in by_pos:
            change = by_pos[index]
            assert old['segment_id'] == change['removed_segment_id']
            assert new['segment_id'] == change['added_segment_id']
            assert new['leakage_group_id'] == change['added_group_id']
        elif old['segment_id'] == correction:
            assert old['target'].replace('击退了了', '击退了') == new['target']
            assert new['data_work_v1']['original_target'] == old['target']
            changed_target += 1
        else:
            assert old == new, index
    assert changed_target == 1
    old_groups = {r['leakage_group_id'] for r in v2}
    added_groups = {v3[index]['leakage_group_id'] for index in by_pos}
    assert len(added_groups) == 7 and not added_groups & old_groups
    assert set(summary['pilot_addition_ids']) == {v3[index]['segment_id'] for index in by_pos}
    assert set(summary['pilot_removal_ids']) == {v2[index]['segment_id'] for index in by_pos}
    assert (V2 / 'canonical/valid.jsonl').read_bytes() == (V3 / 'canonical/valid.jsonl').read_bytes()
    assert (V2 / 'training/sft/valid.jsonl').read_bytes() == (V3 / 'training/sft/valid.jsonl').read_bytes()
    assert (V2 / 'prompt.json').read_bytes() == (V3 / 'prompt.json').read_bytes()
    train_conversations = read_jsonl(V3 / 'training/sft/train.jsonl')
    assert len(train_conversations) == 6928
    for row, conversation in zip(v3, train_conversations, strict=True):
        messages = conversation['messages']
        assert [message['role'] for message in messages] == ['system', 'user', 'assistant']
        assert messages[-1]['content'] == row['target']
        assert messages[1]['content'].endswith('Source text:\n' + row['source'])
        assert row['tokens']['complete'] <= 1024 and row['tokens']['prefix_matches']
    assert len(read_jsonl(V3 / 'training/sft/valid.jsonl')) == 200

    annotations = {r['segment_id']: r for r in read_jsonl(BASE / 'annotations.jsonl')}
    forbidden_ids = set()
    forbidden_groups = set()
    for split in ('valid', 'test', 'challenge', 'train_grpo'):
        for record in read_jsonl(BASE / f'ids/{split}.jsonl'):
            forbidden_ids.add(record['segment_id'])
            forbidden_groups.add(record['leakage_group_id'])
    forbidden_sources = {normalized(annotations[identity]['source']) for identity in forbidden_ids}
    assert not {r['segment_id'] for r in v3} & forbidden_ids
    assert not {r['leakage_group_id'] for r in v3} & forbidden_groups
    assert not {normalized(r['source']) for r in v3} & forbidden_sources
    assert not {r['segment_id'] for r in candidates} & forbidden_ids
    assert not {r['leakage_group_id'] for r in candidates} & forbidden_groups
    assert not {normalized(r['source']) for r in candidates} & forbidden_sources

    mod_root = Path(input_manifest['mod_root'])
    english_files = {}
    for record in candidates:
        source_file = mod_root / record['source_file']
        if source_file not in english_files:
            english_files[source_file] = (sha(source_file), source_file.read_text(encoding='utf-8-sig').splitlines())
        digest, lines = english_files[source_file]
        assert digest == annotations[record['segment_id']]['source_file_sha256']
        assert record['key'] in lines[record['source_line'] - 1]

    receipt = {
        'status': 'PASS_DATA_WORK_V1_READ_ONLY_AUDIT',
        'input_files_hash_verified': len(input_manifest['inputs']),
        'queue_files_hash_verified': queue_files,
        'v3_files_hash_verified': v3_files,
        'candidates': 300,
        'assistant_reviewed': 39,
        'pending_semantic_review': 261,
        'english_source_files_hash_and_line_checked': len(english_files),
        'v2_train_rows': 6928,
        'v3_train_rows': 6928,
        'old_rows_replaced': 7,
        'new_groups_added': 7,
        'target_typo_corrections': changed_target,
        'unchanged_records_exact': 6920,
        'valid_prompt_identical': True,
        'train_export_conversations_exact': 6928,
        'train_sequences_within_1024': 6928,
        'holdout_grpo_id_group_source_overlap': 0,
        'training_status': 'NOT_TRAINED',
    }
    output = REVIEW / 'independent-audit.json'
    output.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(receipt, ensure_ascii=False))


if __name__ == '__main__':
    main()
