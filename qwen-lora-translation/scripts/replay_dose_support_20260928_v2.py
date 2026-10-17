"""Separate immutable namespace for the exploratory replay-dose study."""
from replay_pilot_support_20260927 import ROOT, MLX, EVAL, read, save, append, item, verify, event, sha, utc, read_jsonl

QUEUE=ROOT/'reports/replay-dose-queue-20260928-v2'
REPORT=ROOT/'reports/replay-dose-20260928-v2'
PROTOCOL=ROOT/'configs/replay_dose_20260928_v2.json'
OLD_QUEUE=ROOT/'reports/replay-pilot-queue-20260927'
OLD_REPORT=ROOT/'reports/replay-pilot-20260927'

def check_frozen():
    verify(read(OLD_QUEUE/'freeze.json')['files'])
    frozen=read(QUEUE/'freeze.json');verify(frozen['files']);return frozen

def endpoint_path(arm,step):
    cfg=read(PROTOCOL)
    if step==64:return ROOT/'adapters'/cfg['arms'][arm]['reconstruction_run'].split('/')[-1]/'step-0064'
    return ROOT/'adapters'/cfg['arms'][arm]['original_run'].split('/')[-1]/f'step-{step:04}'

def generation_path(arm,step,split):
    return ROOT/read(PROTOCOL)['generation_run']/'outputs'/f'{split}__{arm}_{step:03}.jsonl'
