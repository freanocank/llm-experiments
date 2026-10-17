"""Same53 positive-only objective contrast; old results remain immutable."""
from replay_pilot_support_20260927 import ROOT,MLX,EVAL,read,read_jsonl,save,append,item,verify,sha,event,utc,Path
QUEUE=ROOT/'reports/deployment-sft-queue-20261008'
REPORT=ROOT/'reports/deployment-sft-20261008'
PROTOCOL=ROOT/'configs/deployment_sft_20261008.json'
OLD_REPORT=ROOT/'reports/deployment-error-dpo-20261008'
PACKAGE=ROOT/'data/prepared/ek2-deployment-errors-v1-20261008'
def check_frozen():
    from deployment_error_support_20261008 import check_frozen as prior
    prior();f=read(QUEUE/'freeze.json');verify(f['files']);return f
def endpoint_path(arm='sft',step=None):
    c=read(PROTOCOL);step=c['steps'] if step is None else step
    assert arm=='sft' and step==c['steps']
    return ROOT/'adapters'/c['arms'][arm]['run'].split('/')[-1]/f'step-{step:04}'
def generation_path(arm,step,split):
    c=read(PROTOCOL);assert arm=='sft' and step==c['steps']
    return ROOT/c['generation_run']/'outputs'/f'{split}__{arm}_{step:03}.jsonl'
