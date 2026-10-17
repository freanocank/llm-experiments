"""Freeze three disjoint Luna review workloads plus a shared blind control set."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / 'reports/data-work-review-v1-20260923'
OUT = REVIEW / 'luna-round1'
QUEUE = ROOT / 'reports/data-work-v1-20260923-attempt03/candidate-queue.jsonl'
DECISIONS = REVIEW / 'review-decisions.jsonl'
CONTROL_IDS = [
    'EK2-e4f44aab8ec8bf4420dd', 'EK2-f921eae2bd432d1ee276',
    'EK2-da91b5811941d886e754', 'EK2-444797a535967cb3e4ad',
    'EK2-71442daf93ae67bc1555', 'EK2-1254ab204a3257c172b9',
    'EK2-2e5ff1a151dd169ad380', 'EK2-6fa47baaa442ed251768',
    'EK2-5c612df5d840e9eefd1c', 'EK2-4266b2f8e36454e99c64',
    'EK2-14440b8736552d48b2cb', 'EK2-a91161df91eec32444b1',
]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line]


def main() -> None:
    queue = read_jsonl(QUEUE)
    reviewed = read_jsonl(DECISIONS)
    by_id = {row['segment_id']: row for row in queue}
    assert len(queue) == len(reviewed) == len(by_id) == 300
    pending = [by_id[row['segment_id']] for row in reviewed
               if row['review_decision'] == 'PENDING_SEMANTIC_REVIEW']
    assert len(pending) == 261
    assert len(CONTROL_IDS) == len(set(CONTROL_IDS)) == 12
    assert not set(CONTROL_IDS) & {row['segment_id'] for row in pending}
    assert all(item in by_id for item in CONTROL_IDS)
    controls = [by_id[identity] for identity in CONTROL_IDS]
    OUT.mkdir(parents=True, exist_ok=False)
    assignments = {}
    for index in range(3):
        own = pending[index * 87:(index + 1) * 87]
        assert len(own) == 87
        records = [{'segment_id': row['segment_id'], 'rank': row['rank'], 'role': 'unique_pending'} for row in own]
        records += [{'segment_id': row['segment_id'], 'rank': row['rank'], 'role': 'shared_blind_control'} for row in controls]
        file = OUT / f'assignment-{index + 1}.jsonl'
        file.write_text(''.join(json.dumps(record, ensure_ascii=False) + '\n' for record in records), encoding='utf-8')
        assignments[file.name] = {'rows': len(records), 'unique_pending': len(own), 'shared_blind_control': len(controls), 'sha256': sha(file)}
    assert len({item for file in range(1, 4)
                for item in [row['segment_id'] for row in read_jsonl(OUT / f'assignment-{file}.jsonl')
                             if row['role'] == 'unique_pending']}) == 261
    manifest = {
        'status': 'ASSIGNMENTS_FROZEN_BLIND_TO_EXISTING_ASSISTANT_DECISIONS',
        'purpose': 'Candidate semantic review, not project-authoritative labels or training data',
        'candidate_queue_sha256': sha(QUEUE),
        'review_decisions_sha256': sha(DECISIONS),
        'assignments': assignments,
        'shared_control_ids': CONTROL_IDS,
        'restrictions': [
            'Agents read candidate-queue and source-context, not existing assistant decisions.',
            'Agents do not edit frozen datasets, v3, status, or the workbook.',
            'No training, external API, or test/challenge reference inspection.',
        ],
    }
    (OUT / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'pending': len(pending), 'agents': 3, 'rows_per_agent': 99, 'shared_controls': 12}))


if __name__ == '__main__':
    main()
