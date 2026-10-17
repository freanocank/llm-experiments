"""Independent replay pilot namespace; all historical science stays frozen."""
from replay_pilot_support_20260927 import ROOT, MLX, EVAL, read, save, append, item, verify, event, sha, utc, read_jsonl, Path

QUEUE = ROOT/'reports/independent-replay-queue-20261004'
REPORT = ROOT/'reports/independent-replay-20261004'
PROTOCOL = ROOT/'configs/independent_replay_20261004.json'
OLD_REPORT = ROOT/'reports/coverage-accum-20261003'

def check_frozen():
    from coverage_accum_support_20261003 import check_frozen as previous
    previous()
    frozen=read(QUEUE/'freeze.json');verify(frozen['files']);return frozen

def endpoint_path(arm,step=None):
    cfg=read(PROTOCOL);step=cfg['steps'] if step is None else step
    assert step==cfg['steps']
    return ROOT/'adapters'/cfg['arms'][arm]['run'].split('/')[-1]/f'step-{step:04}'

def generation_path(arm,step,split):
    cfg=read(PROTOCOL);assert arm=='mixed' and step==cfg['steps']
    return ROOT/cfg['generation_run']/'outputs'/f'{split}__{arm}_{step:03}.jsonl'
