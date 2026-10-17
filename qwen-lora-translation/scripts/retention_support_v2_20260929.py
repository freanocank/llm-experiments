"""Shared paths for the finite DPO plus chosen-NLL ablation."""
from replay_pilot_support_20260927 import ROOT, MLX, EVAL, read, save, append, item, verify, event, sha, utc, read_jsonl, Path

QUEUE = ROOT / 'reports/dpo-retention-queue-20260929-v2'
REPORT = ROOT / 'reports/dpo-retention-20260929-v2'
PROTOCOL = ROOT / 'configs/dpo_retention_v2_20260929.json'
PREVIOUS_QUEUE = ROOT / 'reports/semantic-dpo-queue-20260928-v2'
PREVIOUS_REPORT = ROOT / 'reports/semantic-dpo-20260928-v2'
OLD_REPORT = PREVIOUS_REPORT

def check_frozen():
    from retention_support_20260929 import check_frozen as previous
    previous()
    frozen = read(QUEUE / 'freeze.json')
    verify(frozen['files'])
    return frozen

def endpoint_path(arm, step=54):
    assert step == read(PROTOCOL)['steps']
    return ROOT / 'adapters' / read(PROTOCOL)['arms'][arm]['run'].split('/')[-1] / f'step-{step:04}'

def generation_path(arm, step, split):
    assert arm == 'anchored' and step == 54
    return ROOT / read(PROTOCOL)['generation_run'] / 'outputs' / f'{split}__{arm}_{step:03}.jsonl'
