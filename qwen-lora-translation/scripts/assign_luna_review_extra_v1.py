"""Assign the remaining 27 already assistant-reviewed rows for full blind Luna coverage."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / 'reports/data-work-review-v1-20260923'
OUT = REVIEW / 'luna-round1'
QUEUE = ROOT / 'reports/data-work-v1-20260923-attempt03/candidate-queue.jsonl'


def read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    queue = {row['segment_id']: row for row in read(QUEUE)}
    reviewed = read(REVIEW / 'review-decisions.jsonl')
    shared = set(json.loads((OUT / 'manifest.json').read_text())['shared_control_ids'])
    remaining = [queue[row['segment_id']] for row in reviewed
                 if row['review_decision'] != 'PENDING_SEMANTIC_REVIEW'
                 and row['segment_id'] not in shared]
    assert len(remaining) == 27
    outputs = {}
    for index in range(3):
        subset = remaining[index * 9:(index + 1) * 9]
        assert len(subset) == 9
        path = OUT / f'assignment-extra-{index + 1}.jsonl'
        assert not path.exists()
        path.write_text(''.join(json.dumps({
            'segment_id': row['segment_id'], 'rank': row['rank'],
            'role': 'extra_blind_coverage',
        }, ensure_ascii=False) + '\n' for row in subset), encoding='utf-8')
        outputs[path.name] = {'rows': 9, 'sha256': sha(path)}
    (OUT / 'manifest-extra.json').write_text(json.dumps({
        'status': 'EXTRA_ASSIGNMENTS_FROZEN',
        'purpose': 'All 300 candidate rows receive one Luna judgment; 12 shared controls receive three.',
        'source_queue_sha256': sha(QUEUE),
        'assignments': outputs,
        'blind_to_existing_assistant_decisions': True,
    }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'extra_rows': 27, 'per_agent': 9}))


if __name__ == '__main__':
    main()
