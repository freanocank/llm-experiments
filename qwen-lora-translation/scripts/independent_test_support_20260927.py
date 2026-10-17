"""Shared utilities for the preregistered, finite independent test."""
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / 'runs/2026-09-27_independent_test300_01'
REPORT = ROOT / 'reports/independent-test300-20260927'
QUEUE = ROOT / 'reports/independent-test300-queue-20260927'
PROTOCOL = ROOT / 'configs/independent_test300_20260927.json'
PACKAGE = ROOT / 'data/prepared/ek2-real-v0.1'
MODEL = Path('/home/researcher/Models/mlx/Qwen3.5-4B-MLX-4bit')
MLX_PYTHON = '/home/researcher/venvs/mlx-vlm/bin/python'
EVAL_PYTHON = str(ROOT / '.venv-eval/bin/python')

def utc():
    return datetime.now(timezone.utc).isoformat()

def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for part in iter(lambda: stream.read(1024*1024), b''):
            h.update(part)
    return h.hexdigest()

def read(path):
    return json.loads(Path(path).read_text())

def rows(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]

def save(path, value, *, exclusive=False):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n'
    if exclusive:
        with path.open('x') as stream:
            stream.write(data)
    else:
        temp = path.with_name(path.name+f'.{os.getpid()}.tmp')
        temp.write_text(data)
        temp.replace(path)

def append(path, value):
    with Path(path).open('a') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, allow_nan=False)+'\n')
        stream.flush()
        os.fsync(stream.fileno())

def event(phase, **extra):
    value = {'utc':utc(), 'pid':os.getpid(), 'phase':phase, **extra}
    append(RUN/'logs/events.jsonl', value)
    print(json.dumps(value, ensure_ascii=False), flush=True)

def protocol():
    return read(PROTOCOL)

def cells():
    return [r['system'] for r in protocol()['candidates']] + [f'DS_{i:02}' for i in range(1,11)]

def item(path):
    path = Path(path).resolve()
    return {'path':str(path), 'bytes':path.stat().st_size, 'sha256':sha(path)}

def verify(items):
    for value in items:
        if sha(value['path']) != value['sha256']:
            raise ValueError('Frozen file changed: '+value['path'])

def check_frozen():
    frozen = read(RUN/'inputs/freeze.json')
    verify(frozen['files'])
    return frozen

def check_outputs(cell, prompts):
    result = rows(RUN/f'outputs/{cell}.jsonl')
    assert len(result) == len(prompts) == 300
    assert [(r['segment_id'],r['group_id']) for r in result] == [(p['segment_id'],p['group_id']) for p in prompts]
    assert all(r['cell']==cell and r['status']=='ok' for r in result)
    return result

def api_payload(messages):
    return {'model':'deepseek-flash','messages':messages,'temperature':0,'top_p':1,
            'max_tokens':512,'thinking':{'type':'disabled'},'stream':False,
            'presence_penalty':0,'frequency_penalty':0}

def reserve_usd(payload):
    # UTF-8 bytes upper-bound text tokens; extra 256 covers message framing.
    token_bound = len(json.dumps(payload['messages'],ensure_ascii=False).encode('utf-8'))+256
    return (token_bound*0.3 + 512*1.2)/1_000_000
