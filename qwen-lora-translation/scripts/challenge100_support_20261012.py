"""Shared I/O for the one-shot, fixed-candidate challenge evaluation."""
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path('/workspace/llm-translation-lab/qwen-lora-translation')
PACKAGE = ROOT / 'data/prepared/ek2-real-v0.1'
CONFIG = ROOT / 'configs/challenge100_20261012.json'
RUN = ROOT / 'runs/2026-10-12_challenge100_01'
REPORT = ROOT / 'reports/challenge100-20261012'
QUEUE = ROOT / 'reports/challenge100-queue-20261012'
MODEL = Path('/home/researcher/Models/mlx/Qwen3.5-4B-MLX-4bit')

def utc():
    return datetime.now(timezone.utc).isoformat()

def read(path):
    return json.loads(Path(path).read_text())

def rows(path):
    return [json.loads(x) for x in Path(path).read_text().splitlines() if x.strip()]

def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(8 * 1024**2), b''):
            h.update(chunk)
    return h.hexdigest()

def item(path):
    p = Path(path)
    return {'path': str(p), 'bytes': p.stat().st_size, 'sha256': sha(p)}

def save(path, value, exclusive=False):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    content = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
    if exclusive:
        with p.open('x') as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
    else:
        temporary = p.with_name(p.name + f'.{os.getpid()}.tmp')
        with temporary.open('w') as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, p)

def append(path, value):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('a') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, allow_nan=False) + '\n')
        stream.flush()
        os.fsync(stream.fileno())

def event(name, **fields):
    value = {'utc': utc(), 'event': name, 'pid': os.getpid(), **fields}
    append(RUN / 'logs/events.jsonl', value)
    print(json.dumps(value, ensure_ascii=False), flush=True)

def verify(files):
    for f in files:
        assert sha(f['path']) == f['sha256'], 'SOURCE_DRIFT: ' + f['path']

def check_frozen():
    verify(read(RUN / 'inputs/freeze.json')['files'])

def failure(stage):
    import traceback
    save(RUN / f'logs/failure-{stage}-{os.getpid()}.json',
         {'utc': utc(), 'stage': stage, 'traceback': traceback.format_exc(), 'pid': os.getpid()}, exclusive=True)
    save(QUEUE / 'state.json', {'status': 'FAILED', 'stage': stage, 'utc': utc(), 'pid': os.getpid()})
