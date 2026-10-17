"""Shared file utilities for the fixed sixteen-condition replication."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[2]
S = 'You are Qwen, created by Alibaba Cloud. You are a helpful assistant.'
CONDITIONS = ['A', 'B', 'A_plus_S', 'B_empty_system']
TERMS = {
    'craft': 'She crafted a health potion from three green herbs at camp.',
    'support': 'Their support roamed mid and set up two kills.',
}


def now():
    return datetime.now(timezone.utc).isoformat()


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def text_sha(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def object_sha(value):
    return text_sha(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')))


def read_rows(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    tmp.replace(path)


def write_rows(path, rows):
    Path(path).write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows), encoding='utf-8')


def construct(p):
    start = '<|im_start|>system\n'
    middle = '<|im_end|>\n<|im_start|>user\n'
    end = '<|im_end|>\n<|im_start|>assistant\n'
    return {'A': p, 'A_plus_S': S + '\n' + p,
            'B_empty_system': start + middle + p + end,
            'B': start + S + middle + p + end}


def compare_ids(current, previous):
    shared = min(len(current), len(previous))
    first = next((i for i in range(shared) if current[i] != previous[i]), None)
    if first is None and len(current) != len(previous):
        first = shared
    return {'equal': current == previous, 'current_count': len(current), 'previous_count': len(previous),
            'first_difference_zero_based': first,
            'current_token_at_difference': current[first] if first is not None and first < len(current) else None,
            'previous_token_at_difference': previous[first] if first is not None and first < len(previous) else None}
