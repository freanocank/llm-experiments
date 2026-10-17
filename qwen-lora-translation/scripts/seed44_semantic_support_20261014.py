"""Isolated namespace for restarting the existing semantic DPO at frozen Seed44."""
from replay_pilot_support_20260927 import (
    ROOT, MLX, EVAL, read, read_jsonl, save, append, item, verify, sha, event, utc, Path,
)

QUEUE = ROOT / 'reports/seed44-semantic-queue-20261014'
REPORT = ROOT / 'reports/seed44-semantic-20261014'
PROTOCOL = ROOT / 'configs/seed44_semantic_20261014.json'
PACKAGE = ROOT / 'data/prepared/ek2-deployment-errors-round2-v2-20261008'


def check_frozen():
    frozen = read(QUEUE / 'freeze.json')
    verify(frozen['files'])
    return frozen


def endpoint_path(arm='dpo', step=None):
    cfg = read(PROTOCOL)
    step = cfg['steps'] if step is None else step
    assert arm == 'dpo' and step == cfg['steps']
    return ROOT / 'adapters' / cfg['arms'][arm]['run'].split('/')[-1] / f'step-{step:04}'


def generation_path(arm, step, split):
    cfg = read(PROTOCOL)
    assert arm == 'dpo' and step == cfg['steps'] and split in ('dev200', 'regression300')
    return ROOT / cfg['generation_run'] / 'outputs' / f'{split}__{arm}_{step:03}.jsonl'
