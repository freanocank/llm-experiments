"""Split boilerplate Luna judgments into small blind re-review batches."""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'reports/data-work-review-v1-20260923/luna-round1'
OUT = BASE / 'redo-assignments'


def records(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    candidates = {r['segment_id']: r for r in records(ROOT / 'reports/data-work-v1-20260923-attempt03/candidate-queue.jsonl')}
    flagged = []
    for origin in (1, 2, 3):
        primary = records(BASE / f'labels-agent-{origin}.jsonl') + records(BASE / f'labels-extra-agent-{origin}.jsonl')
        overlay = {r['segment_id']: r for r in records(BASE / f'errata-agent-{origin}.jsonl')}
        assert len(primary) == 108 and len({r['segment_id'] for r in primary}) == 108
        effective = []
        for row in primary:
            if row['segment_id'] in overlay:
                row = {**row, 'reason_zh': overlay[row['segment_id']]['new_reason_zh'],
                       'luna_decision': overlay[row['segment_id']]['new_decision']}
            effective.append(row)
        frequency = Counter(row['reason_zh'] for row in effective)
        for row in effective:
            if frequency[row['reason_zh']] >= 2:
                flagged.append((origin, row['segment_id'], row['rank']))
    assert len({identity for _, identity, _ in flagged}) == len(flagged), 'Shared controls must not be generic here'
    distributed = defaultdict(list)
    for origin, identity, rank in sorted(flagged, key=lambda r: r[2]):
        available = [agent for agent in (1, 2, 3) if agent != origin]
        target = min(available, key=lambda agent: (len(distributed[agent]), agent))
        distributed[target].append({'segment_id': identity, 'rank': rank, 'role': 'redo_boilerplate_blind'})
    OUT.mkdir(parents=True, exist_ok=False)
    files = {}
    for agent in (1, 2, 3):
        assigned = distributed[agent]
        for batch_number, start in enumerate(range(0, len(assigned), 10), 1):
            batch = assigned[start:start + 10]
            path = OUT / f'assignment-agent-{agent}-batch-{batch_number}.jsonl'
            path.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in batch), encoding='utf-8')
            files[path.name] = {'rows': len(batch), 'sha256': sha(path)}
    (OUT / 'manifest.json').write_text(json.dumps({
        'status': 'BLIND_SMALL_BATCH_REVIEW_FROZEN',
        'reason': 'Repeated boilerplate reason in the initial effective Luna annotation; such rows cannot be treated as checked.',
        'flagged_records': len(flagged),
        'per_agent': {str(agent): len(distributed[agent]) for agent in (1, 2, 3)},
        'files': files,
        'source_candidate_queue_sha256': sha(ROOT / 'reports/data-work-v1-20260923-attempt03/candidate-queue.jsonl'),
        'no_training_until_resolved': True,
    }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'flagged_records': len(flagged), 'per_agent': {str(i): len(distributed[i]) for i in (1, 2, 3)}, 'batch_files': len(files)}))


if __name__ == '__main__':
    main()
