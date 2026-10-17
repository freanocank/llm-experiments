"""New data-only DPO comparison namespace; historical artifacts remain immutable."""
from replay_pilot_support_20260927 import ROOT, MLX, EVAL, read, read_jsonl, save, append, item, verify, sha, event, utc, Path

QUEUE=ROOT/'reports/deployment-error-queue-20261008'
REPORT=ROOT/'reports/deployment-error-dpo-20261008'
PROTOCOL=ROOT/'configs/deployment_error_dpo_20261008.json'
OLD_REPORT=ROOT/'reports/error-coverage-20261004'
PACKAGE=ROOT/'data/prepared/ek2-deployment-errors-v1-20261008'


def check_frozen():
    from error_coverage_low_lr_support_20261006 import check_frozen as previous
    previous();frozen=read(QUEUE/'freeze.json');verify(frozen['files']);return frozen


def endpoint_path(arm='dpo',step=None):
    cfg=read(PROTOCOL);step=cfg['steps'] if step is None else step
    assert arm=='dpo' and step==cfg['steps']
    return ROOT/'adapters'/cfg['arms'][arm]['run'].split('/')[-1]/f'step-{step:04}'


def generation_path(arm,step,split):
    cfg=read(PROTOCOL);assert arm=='dpo' and step==cfg['steps']
    return ROOT/cfg['generation_run']/'outputs'/f'{split}__{arm}_{step:03}.jsonl'
