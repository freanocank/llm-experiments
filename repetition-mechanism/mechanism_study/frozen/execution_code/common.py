"""Pure-Python provenance and exact-token repetition utilities."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parent / 'term-sense-interp'
LEGACY_SOURCE = PROJECT / 'results' / 'article_shots_20260919'
FINAL_SOURCE = ROOT.parent / 'base-instruct-shot-ablation' / 'experiment'
SOURCE = FINAL_SOURCE if FINAL_SOURCE.exists() else LEGACY_SOURCE
OLD = PROJECT / 'results' / 'article_factorial_20260918' / 'long_examples.jsonl'
EOS = {151643, 151645}


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def object_hash(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def load_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def save_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    tmp.replace(path)


def save_jsonl(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows))


def append_row(path, row):
    with Path(path).open('a') as stream:
        stream.write(json.dumps(row, ensure_ascii=False) + '\n')
        stream.flush()


def require_release(source=None):
    path = (Path(source) if source else SOURCE) / 'INFERENCE_RELEASED.json'
    if not path.exists():
        raise RuntimeError('Waiting for the primary task: INFERENCE_RELEASED.json is absent.')
    value = json.loads(path.read_text())
    if value.get('released') is not True:
        raise RuntimeError('Primary task has not released MPS.')
    return {'path': str(path), 'sha256': digest(path), 'value': value}


def longest_cycle(ids, max_period=256, min_copies=3):
    """Longest contiguous periodic run; ties favor primitive period then earlier start.

    Includes partial final copies in coverage, but requires >= min_copies full ones.
    Does not count an EOS as part of a repeated cycle.
    """
    ids = list(ids)
    if ids and ids[-1] in EOS:
        ids.pop()
    best = None
    for period in range(1, min(max_period, len(ids) // min_copies) + 1):
        matched = 0
        for index in range(period, len(ids)):
            matched = matched + 1 if ids[index] == ids[index-period] else 0
            coverage = matched + period
            if coverage < min_copies * period:
                continue
            start = index - coverage + 1
            key = (coverage, -period, -start)
            if best is None or key > best[0]:
                best = (key, {'start': start, 'end_exclusive': index+1,
                    'period': period, 'coverage_tokens': coverage,
                    'full_copies': coverage // period,
                    'unit_token_ids': ids[start:start+period]})
    return best[1] if best else None


def audit_rows(rows):
    result = []
    for row in rows:
        ids = row['generated_token_ids']
        cycle = longest_cycle(ids)
        result.append({'source_id': row.get('case_id', row['record_id']),
            'variant': row['variant'], 'term': row['term'],
            'shots': row.get('shots', row.get('n_shots', 8)),
            'first_line': row['gen_first_line'], 'output_tokens': len(ids),
            'stop_reason': row['stop_reason'], 'exact_cycle': cycle,
            'loop_probe_eligible': row['variant'].endswith('_plain') and bool(cycle and cycle['period'] <= 64),
            'excerpt': row['gen'][:400], 'ending': row['gen'][-200:]})
    return result
