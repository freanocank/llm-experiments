"""Versioned namespace for the preregistered masked chosen-span experiment."""
from replay_pilot_support_20260927 import ROOT, MLX, EVAL, read, read_jsonl, save, append, item, verify, sha, event, utc, Path

QUEUE = ROOT/'reports/error-span-anchor-queue-20261009'
REPORT = ROOT/'reports/error-span-anchor-20261009'
PROTOCOL = ROOT/'configs/error_span_anchor_execution_20261009.json'
PREREG = ROOT/'configs/error_span_anchor_20261009.json'
OLD_REPORT = ROOT/'reports/deployment-priority-20261009'
PACKAGE = ROOT/'data/prepared/ek2-deployment-errors-round2-v2-20261008'

def check_frozen():
    from deployment_priority_support_20261009 import check_frozen as previous
    previous()
    cfg=read(PROTOCOL); pre=read(PREREG)
    verify([cfg['preregistered_protocol'], *pre['inputs'], pre['control']['protocol']])
    for key in ['initializer','initializer_sha256','base_model','rank','layers','scale','learning_rate','DPO_beta','focus_alpha','steps','seed']:
        assert cfg[key]==pre[key], key
    assert cfg['arms']['dpo']['run']==pre['new_run'] and cfg['result_key']==pre['result_key']
    frozen=read(QUEUE/'freeze.json'); verify(frozen['files']); return frozen

def endpoint_path(arm='dpo', step=None):
    cfg=read(PROTOCOL); step=cfg['steps'] if step is None else step
    assert arm=='dpo' and step==44
    return ROOT/'adapters'/cfg['arms'][arm]['run'].split('/')[-1]/f'step-{step:04}'

def generation_path(arm,step,split):
    cfg=read(PROTOCOL); assert arm=='dpo' and step==44
    return ROOT/cfg['generation_run']/'outputs'/f'{split}__{arm}_{step:03}.jsonl'
