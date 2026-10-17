"""Versioned namespace; no changes to earlier scientific attempts."""
from replay_pilot_support_20260927 import ROOT, MLX, EVAL, read, save, append, item, verify, event, sha, utc, read_jsonl, Path

QUEUE = ROOT / 'reports/coverage-dpo-queue-20261003-v2'
REPORT = ROOT / 'reports/coverage-dpo-20261003-v2'
PROTOCOL = ROOT / 'configs/coverage_dpo_v2_20261003.json'
OLD_REPORT = ROOT / 'reports/dpo-retention-20260929-v2'


def check_frozen():
    from retention_support_v2_20260929 import check_frozen as previous
    previous()
    frozen = read(QUEUE / 'freeze.json')
    verify(frozen['files'])
    return frozen


def endpoint_path(arm, step=None):
    cfg = read(PROTOCOL)
    step = cfg['steps'] if step is None else step
    assert step == cfg['steps']
    return ROOT / 'adapters' / cfg['arms'][arm]['run'].split('/')[-1] / f'step-{step:04}'


def generation_path(arm, step, split):
    cfg = read(PROTOCOL)
    assert arm in cfg['arms'] and step == cfg['steps']
    return ROOT / cfg['generation_run'] / 'outputs' / f'{split}__{arm}_{step:03}.jsonl'
