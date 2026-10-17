"""Validate Luna annotations, retain provenance, and summarize disagreement.

This script never modifies training data or treats model labels as project gold.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from corpus_rules import BRACKET, ICON, MARKUP, REFERENCE


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'reports/data-work-review-v1-20260923/luna-round1'
QUEUE = ROOT / 'reports/data-work-v1-20260923-attempt03/candidate-queue.jsonl'
REVIEW = ROOT / 'reports/data-work-review-v1-20260923/review-decisions.jsonl'
LABELS = {'keep', 'exclude', 'correct_with_evidence', 'needs_game_context',
          'source_revision_uncertain', 'PENDING_SEMANTIC_REVIEW'}
CONFIDENCE = {'high', 'medium', 'low'}


def rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def assert_label(item: dict, source: dict, label_key='luna_decision', reason_key='reason_zh',
                 confidence_key='confidence', target_key='proposed_target') -> None:
    assert item[label_key] in LABELS, item
    assert isinstance(item[reason_key], str) and len(item[reason_key].strip()) >= 12, item
    assert item[confidence_key] in CONFIDENCE, item
    proposal = item.get(target_key)
    if item[label_key] == 'correct_with_evidence':
        assert isinstance(proposal, str) and proposal.strip(), item
        assert proposal != source['original_target'], item
    else:
        assert proposal is None or proposal == '', item


def format_risk(source: str, proposal: str | None) -> list[str]:
    if not proposal:
        return []
    flags = []
    for name, pattern in (('brackets', BRACKET), ('references', REFERENCE),
                          ('icons', ICON), ('markup', MARKUP)):
        if Counter(pattern.findall(source)) != Counter(pattern.findall(proposal)):
            flags.append(name + '_mismatch')
    if source.count('\\n') != proposal.count('\\n'):
        flags.append('escaped_newline_count_difference')
    return flags


def main() -> None:
    queue = rows(QUEUE)
    by_id = {record['segment_id']: record for record in queue}
    assert len(queue) == len(by_id) == 300
    existing = {record['segment_id']: record for record in rows(REVIEW)}
    manifest = json.loads((BASE / 'manifest.json').read_text())
    extra_manifest = json.loads((BASE / 'manifest-extra.json').read_text())
    redo_manifest = json.loads((BASE / 'redo-assignments/manifest.json').read_text())
    assert sha(QUEUE) == manifest['candidate_queue_sha256'] == extra_manifest['source_queue_sha256'] == redo_manifest['source_candidate_queue_sha256']
    full = defaultdict(list)
    raw_count = 0
    raw_missing_correction_target = 0
    errata_count = 0
    redo_count = 0
    flagged_origin = {}
    input_hashes = {
        'candidate-queue.jsonl': sha(QUEUE), 'review-decisions.jsonl': sha(REVIEW),
        'manifest.json': sha(BASE / 'manifest.json'),
        'manifest-extra.json': sha(BASE / 'manifest-extra.json'),
        'redo-assignments/manifest.json': sha(BASE / 'redo-assignments/manifest.json'),
    }
    for agent in (1, 2, 3):
        assignments = []
        originals = []
        for assignment_name, label_name in ((f'assignment-{agent}.jsonl', f'labels-agent-{agent}.jsonl'),
                                            (f'assignment-extra-{agent}.jsonl', f'labels-extra-agent-{agent}.jsonl')):
            assignment_path = BASE / assignment_name
            label_path = BASE / label_name
            assignment = rows(assignment_path)
            labeled = rows(label_path)
            assert len(assignment) == len(labeled)
            assert sha(assignment_path) == (manifest if 'extra' not in assignment_name else extra_manifest)['assignments'][assignment_name]['sha256']
            for source_assignment, item in zip(assignment, labeled, strict=True):
                assert (item['segment_id'], item['rank'], item['role']) == (
                    source_assignment['segment_id'], source_assignment['rank'], source_assignment['role'])
                assert item['luna_decision'] in LABELS
                assert isinstance(item['reason_zh'], str) and len(item['reason_zh'].strip()) >= 12
                assert item['confidence'] in CONFIDENCE
                if item['luna_decision'] == 'correct_with_evidence' and not item.get('proposed_target'):
                    raw_missing_correction_target += 1
                assert isinstance(item['evidence'], list)
            assignments.extend(assignment)
            originals.extend(labeled)
            input_hashes[label_name] = sha(label_path)
            input_hashes[assignment_name] = sha(assignment_path)
        assert len(originals) == 108 and len({r['segment_id'] for r in originals}) == 108
        raw_count += len(originals)

        errata_path = BASE / f'errata-agent-{agent}.jsonl'
        errata = rows(errata_path)
        assert len(errata) == len({r['segment_id'] for r in errata})
        assert {r['segment_id'] for r in errata} <= {r['segment_id'] for r in originals}
        by_erratum = {record['segment_id']: record for record in errata}
        for record in errata:
            assert_label(record, by_id[record['segment_id']], 'new_decision',
                         'new_reason_zh', 'new_confidence', 'new_proposed_target')
        errata_count += len(errata)
        input_hashes[errata_path.name] = sha(errata_path)

        effective = []
        for original in originals:
            identity = original['segment_id']
            item = dict(original)
            provenance = ['raw_luna']
            if identity in by_erratum:
                change = by_erratum[identity]
                item.update({'luna_decision': change['new_decision'],
                             'reason_zh': change['new_reason_zh'],
                             'confidence': change['new_confidence'],
                             'proposed_target': change.get('new_proposed_target')})
                provenance.append('self_audit_erratum')
            assert_label(item, by_id[identity])
            item['format_risks_if_proposal_used'] = format_risk(by_id[identity]['source'], item.get('proposed_target'))
            item['agent'] = f'gpt-6-luna-agent-{agent}'
            item['provenance'] = provenance
            full[identity].append(item)
            effective.append(item)
        frequency = Counter(item['reason_zh'] for item in effective)
        for item in effective:
            if frequency[item['reason_zh']] >= 2:
                assert item['segment_id'] not in flagged_origin
                flagged_origin[item['segment_id']] = agent

    redo = {}
    target_counts = Counter()
    for assignment_name, metadata in redo_manifest['files'].items():
        target_agent = int(assignment_name.split('-')[2])
        batch_number = int(assignment_name.rsplit('-', 1)[1].removesuffix('.jsonl'))
        assignment_path = BASE / 'redo-assignments' / assignment_name
        label_path = BASE / f'redo-labels-agent-{target_agent}-batch-{batch_number}.jsonl'
        assert sha(assignment_path) == metadata['sha256']
        input_hashes[f'redo-assignments/{assignment_name}'] = sha(assignment_path)
        assigned = rows(assignment_path)
        labeled = rows(label_path)
        assert len(assigned) == len(labeled) == metadata['rows']
        for task, item in zip(assigned, labeled, strict=True):
            assert (item['segment_id'], item['rank'], item['role']) == (
                task['segment_id'], task['rank'], task['role'])
            assert item['segment_id'] not in redo
            assert_label(item, by_id[item['segment_id']])
            assert isinstance(item['evidence'], list)
            redo[item['segment_id']] = item
        input_hashes[label_path.name] = sha(label_path)
        redo_count += len(labeled)
        target_counts[target_agent] += len(labeled)
    assert set(redo) == set(flagged_origin)
    assert {str(agent): target_counts[agent] for agent in (1, 2, 3)} == redo_manifest['per_agent']
    for identity, update in redo.items():
        origin = flagged_origin[identity]
        match = [item for item in full[identity] if item['agent'] == f'gpt-6-luna-agent-{origin}']
        assert len(match) == 1
        item = match[0]
        item.update({'luna_decision': update['luna_decision'],
                     'reason_zh': update['reason_zh'],
                     'confidence': update['confidence'],
                     'proposed_target': update.get('proposed_target'),
                     'evidence': update['evidence']})
        item['provenance'].append('small_batch_blind_redo')
        item['format_risks_if_proposal_used'] = format_risk(by_id[identity]['source'], item.get('proposed_target'))
    assert raw_count == 324 and redo_count == redo_manifest['flagged_records']
    assert len(full) == 300
    controls = set(manifest['shared_control_ids'])
    assert all(len(assessments) == (3 if identity in controls else 1)
               for identity, assessments in full.items())

    merged = []
    consensus = []
    for record in queue:
        identity = record['segment_id']
        assessments = sorted(full[identity], key=lambda item: item['agent'])
        counts = Counter(a['luna_decision'] for a in assessments)
        most = counts.most_common()
        label = most[0][0] if most[0][1] >= 2 or len(assessments) == 1 else 'DISAGREEMENT'
        unanimous = len(counts) == 1 if len(assessments) == 3 else None
        original_assistant = existing[identity]['review_decision']
        item = {
            'segment_id': identity,
            'rank': record['rank'],
            'luna_label': label,
            'luna_assessments': assessments,
            'shared_control': identity in controls,
            'unanimous': unanimous,
            'assistant_previous_label': original_assistant,
            'project_human_certified': False,
            'model_generated_proposal_train_ready': False,
        }
        merged.append(item)
        if identity in controls:
            consensus.append({'segment_id': identity,
                              'labels': [a['luna_decision'] for a in assessments],
                              'unanimous': unanimous, 'majority_label': label,
                              'prior_assistant_label': original_assistant})

    answer = {
        'status': 'LUNA_FIRST_PASS_REVIEWED_WITH_AUDIT_NOT_PROJECT_GOLD_NOT_TRAINED',
        'candidate_rows': len(merged),
        'raw_assessments': raw_count,
        'raw_correction_labels_missing_target_repaired_by_errata': raw_missing_correction_target,
        'self_audit_errata': errata_count,
        'small_batch_redo_rows': redo_count,
        'shared_control_rows': len(controls),
        'shared_control_unanimous': sum(c['unanimous'] for c in consensus),
        'shared_control_disagreements': sum(not c['unanimous'] for c in consensus),
        'luna_label_counts': dict(Counter(r['luna_label'] for r in merged)),
        'proposals_with_format_risk': sum(any(a['format_risks_if_proposal_used'] for a in r['luna_assessments']) for r in merged),
        'limits': [
            'All judgments come from the same Luna model family; agreement is not independent human validation.',
            'Luna corrections are suggestions and have not replaced project translations or entered training.',
            'Game UI function and source-version drift remain uncertain for some rows.',
        ],
    }
    (BASE / 'luna-labels-all.jsonl').write_text(''.join(json.dumps(item, ensure_ascii=False) + '\n' for item in merged), encoding='utf-8')
    (BASE / 'shared-control-agreement.json').write_text(json.dumps(consensus, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (BASE / 'summary.json').write_text(json.dumps(answer, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    input_hashes['luna-labels-all.jsonl'] = sha(BASE / 'luna-labels-all.jsonl')
    input_hashes['shared-control-agreement.json'] = sha(BASE / 'shared-control-agreement.json')
    input_hashes['summary.json'] = sha(BASE / 'summary.json')
    (BASE / 'output-manifest.json').write_text(json.dumps(input_hashes, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(answer, ensure_ascii=False))


if __name__ == '__main__':
    main()
