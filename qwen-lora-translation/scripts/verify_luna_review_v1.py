"""Independent read-only audit of the Luna annotation outputs."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

from corpus_rules import BRACKET, ICON, MARKUP, REFERENCE


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'reports/data-work-review-v1-20260923/luna-round1'
QUEUE = ROOT / 'reports/data-work-v1-20260923-attempt03/candidate-queue.jsonl'
PRIOR = ROOT / 'reports/data-work-review-v1-20260923/review-decisions.jsonl'
V3_MANIFEST = ROOT / 'data/prepared/ek2-sft-v3-curated-pilot-20260923/manifest.json'
FROZEN_V3_MANIFEST_SHA256 = '79eb1c87c5b70d9973b6ccb7677ff12ba4e6b341a138a29252bf6e1c23063402'


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def records(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line]


def format_flags(source: str, target: str) -> set[str]:
    flags = set()
    for name, pattern in (('brackets', BRACKET), ('references', REFERENCE),
                          ('icons', ICON), ('markup', MARKUP)):
        if Counter(pattern.findall(source)) != Counter(pattern.findall(target)):
            flags.add(name + '_mismatch')
    if source.count('\\n') != target.count('\\n'):
        flags.add('escaped_newline_count_difference')
    return flags


def main() -> None:
    manifest = json.loads((BASE / 'output-manifest.json').read_text())
    for name, digest in manifest.items():
        if name == 'candidate-queue.jsonl':
            file = QUEUE
        elif name == 'review-decisions.jsonl':
            file = PRIOR
        else:
            file = BASE / name
        assert file.is_file() and sha(file) == digest, file
    queue = records(QUEUE)
    output = records(BASE / 'luna-labels-all.jsonl')
    assert len(queue) == len(output) == 300
    assert len({row['segment_id'] for row in output}) == 300
    assert [row['segment_id'] for row in queue] == [row['segment_id'] for row in output]
    summary = json.loads((BASE / 'summary.json').read_text())
    assert summary['luna_label_counts'] == dict(Counter(row['luna_label'] for row in output))
    assert sum(len(row['luna_assessments']) for row in output) == 324
    assert sum(row['shared_control'] for row in output) == 12
    assert sum(row['unanimous'] is True for row in output) == 7
    assert sum(row['unanimous'] is False for row in output) == 5
    flagged = 0
    for source, reviewed in zip(queue, output, strict=True):
        assert reviewed['project_human_certified'] is False
        assert reviewed['model_generated_proposal_train_ready'] is False
        risk_this_row = False
        for assessment in reviewed['luna_assessments']:
            proposal = assessment.get('proposed_target')
            expected = format_flags(source['source'], proposal) if proposal else set()
            assert expected == set(assessment['format_risks_if_proposal_used']), source['segment_id']
            if expected:
                risk_this_row = True
        flagged += risk_this_row
    assert flagged == summary['proposals_with_format_risk'] == 41
    assert sha(V3_MANIFEST) == FROZEN_V3_MANIFEST_SHA256
    receipt = {
        'status': 'PASS_LUNA_REVIEW_READ_ONLY_AUDIT',
        'hashed_inputs_and_outputs_verified': len(manifest),
        'distinct_candidates': 300,
        'total_effective_assessments': 324,
        'shared_controls': 12,
        'unanimous_control_labels': 7,
        'proposal_format_risk_rows': 41,
        'model_labels_not_project_gold': True,
        'training_data_unchanged': True,
    }
    (BASE / 'independent-audit.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(receipt, ensure_ascii=False))


if __name__ == '__main__':
    main()
