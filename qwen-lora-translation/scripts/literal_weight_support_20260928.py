"""I/O namespace for literal-weight SFT ablation."""
from replay_pilot_support_20260927 import ROOT, MLX, EVAL, read, save, append, item, verify, event, sha, utc, read_jsonl, Path
QUEUE=ROOT/'reports/literal-weight-queue-20260928-v2'
REPORT=ROOT/'reports/literal-weight-20260928'
PROTOCOL=ROOT/'configs/literal_weight_v2_20260928.json'
OLD_QUEUE=ROOT/'reports/replay-pilot-queue-20260927'
OLD_REPORT=ROOT/'reports/replay-pilot-20260927'
def check_frozen():
    verify(read(OLD_QUEUE/'freeze.json')['files'])
    frozen=read(QUEUE/'freeze.json');verify(frozen['files']);return frozen
def endpoint_path(arm,step=256):
    assert step==256
    return ROOT/'adapters'/read(PROTOCOL)['arms'][arm]['run'].split('/')[-1]/'step-0256'
def generation_path(arm,step,split):
    assert step==256
    return ROOT/read(PROTOCOL)['generation_run']/'outputs'/f'{split}__{arm}_{step:03}.jsonl'
