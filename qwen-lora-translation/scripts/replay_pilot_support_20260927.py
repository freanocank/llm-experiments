"""Version-specific I/O for a finite post-test replay experiment."""
import json
import os
from pathlib import Path
from sft_support import sha, utc, read_jsonl

ROOT=Path(__file__).resolve().parents[1]
QUEUE=ROOT/'reports/replay-pilot-queue-20260927'
REPORT=ROOT/'reports/replay-pilot-20260927'
PROTOCOL=ROOT/'configs/replay_pilot_20260927.json'
MLX='/home/researcher/venvs/mlx-vlm/bin/python'
EVAL=str(ROOT/'.venv-eval/bin/python')

def read(path):return json.loads(Path(path).read_text())
def item(path):
    path=Path(path).resolve()
    return {'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size}
def save(path,value,exclusive=False):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    text=json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    if exclusive:
        with path.open('x') as f:f.write(text)
    else:
        tmp=path.with_name(path.name+f'.{os.getpid()}.tmp');tmp.write_text(text);tmp.replace(path)
def append(path,value):
    with Path(path).open('a') as f:
        f.write(json.dumps(value,ensure_ascii=False,allow_nan=False)+'\n');f.flush()
def event(run,phase,**kw):
    data={'utc':utc(),'pid':os.getpid(),'phase':phase,**kw}
    append(run/'logs/events.jsonl',data);print(json.dumps(data,ensure_ascii=False),flush=True)
def verify(items):
    for f in items:
        assert sha(f['path'])==f['sha256'],'Hash changed: '+f['path']
def check_frozen():
    frozen=read(QUEUE/'freeze.json');verify(frozen['files']);return frozen
