"""Versioned bindings for the preregistered two-context UL trial."""
from replay_pilot_support_20260927 import ROOT,MLX,EVAL,read,read_jsonl,save,append,item,verify,sha,event,utc,Path
QUEUE=ROOT/'reports/ul-context-refresh-queue-20261009'
REPORT=ROOT/'reports/ul-context-refresh-20261009'
PROTOCOL=ROOT/'configs/ul_context_refresh_execution_20261009.json'
PREREG=ROOT/'configs/ul_context_refresh_20261009.json'
OLD_REPORT=ROOT/'reports/error-token-ul-v9-20261009'
PACKAGE=ROOT/'data/prepared/ek2-deployment-errors-round2-v2-20261008'

def check_frozen():
    from error_token_ul_support_v9_20261009 import check_frozen as parent
    parent()
    cfg=read(PROTOCOL);pre=read(PREREG)
    verify([cfg['preregistered_protocol'],pre['source_pairs'],pre['training_order'],pre['focus_masks'],pre['auxiliary_contexts'],pre['primary_control']['protocol'],*pre['frozen_data'],*pre['evidence']])
    for key in ['initializer','initializer_sha256','base_model','rank','layers','scale','learning_rate','DPO_beta','local_alpha','steps','seed','reference_cache_source','reference_cache_sha256']:
        assert cfg[key]==pre[key],key
    assert cfg['arms']['dpo']['run']==pre['run'] and cfg['result_key']==pre['result_key']
    assert cfg['budget']==pre['budget'] and cfg['generation_run']==pre['generation_run']
    assert cfg['auxiliary_contexts']==pre['auxiliary_contexts']
    frozen=read(QUEUE/'freeze.json');verify(frozen['files']);return frozen

def endpoint_path(arm='dpo',step=None):
    cfg=read(PROTOCOL);step=cfg['steps'] if step is None else step
    assert arm=='dpo' and step==44
    return ROOT/'adapters'/cfg['arms'][arm]['run'].split('/')[-1]/f'step-{step:04}'

def generation_path(arm,step,split):
    cfg=read(PROTOCOL);assert arm=='dpo' and step==44
    return ROOT/cfg['generation_run']/'outputs'/f'{split}__{arm}_{step:03}.jsonl'
