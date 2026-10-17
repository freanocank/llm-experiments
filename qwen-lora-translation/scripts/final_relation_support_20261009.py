from replay_pilot_support_20260927 import ROOT,MLX,EVAL,read,read_jsonl,save,append,item,verify,sha,event,utc,Path
QUEUE=ROOT/'reports/final-relation-sft-queue-20261009'
REPORT=ROOT/'reports/final-relation-sft-20261009'
PROTOCOL=ROOT/'configs/final_relation_sft_20261009.json'
OLD_REPORT=ROOT/'reports/deployment-error-dpo-20261008'
PACKAGE=ROOT/'data/prepared/ek2-final-relation-sft-20261009'
def check_frozen():
    f=read(QUEUE/'freeze.json');verify(f['files']);verify(read(PROTOCOL)['frozen_data']);return f
def endpoint_path(arm='sft',step=None):
    c=read(PROTOCOL);step=c['steps'] if step is None else step
    assert arm=='sft' and step==c['steps']
    return ROOT/'adapters'/c['run'].split('/')[-1]/f'step-{step:04}'
def generation_path(arm,step,split):
    c=read(PROTOCOL);assert arm=='sft' and step==c['steps']
    return ROOT/c['generation_run']/'outputs'/f'{split}__{arm}_{step:03}.jsonl'
