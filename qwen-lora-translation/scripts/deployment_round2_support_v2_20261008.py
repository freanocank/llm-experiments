"""New data-only DPO comparison namespace; historical artifacts remain immutable."""
from replay_pilot_support_20260927 import ROOT, MLX, EVAL, read, read_jsonl, save, append, item, verify, sha, event, utc, Path

QUEUE=ROOT/'reports/deployment-round2-v2-queue-20261008'
REPORT=ROOT/'reports/deployment-round2-v2-20261008'
PROTOCOL=ROOT/'configs/deployment_round2_v2_20261008.json'
OLD_REPORT=ROOT/'reports/negative-refresh-v2-20261008'
PACKAGE=ROOT/'data/prepared/ek2-deployment-errors-round2-v2-20261008'


def check_frozen():
    from negative_refresh_support_v2_20261008 import check_frozen as previous
    previous();frozen=read(QUEUE/'freeze.json');verify(frozen['files']);return frozen


def endpoint_path(arm='dpo',step=None):
    cfg=read(PROTOCOL);step=cfg['steps'] if step is None else step
    assert arm=='dpo' and step==cfg['steps']
    return ROOT/'adapters'/cfg['arms'][arm]['run'].split('/')[-1]/f'step-{step:04}'


def generation_path(arm,step,split):
    cfg=read(PROTOCOL);assert arm=='dpo' and step==cfg['steps']
    return ROOT/cfg['generation_run']/'outputs'/f'{split}__{arm}_{step:03}.jsonl'
