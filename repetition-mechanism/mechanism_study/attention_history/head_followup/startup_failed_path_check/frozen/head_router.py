"""Independent sequence probe and query-head-specific key masking."""
from contextlib import contextmanager
import random
import torch
from transformers.models.qwen2 import modeling_qwen2 as qwen


class HeadRouter:
    def __init__(self):
        self.original=qwen.ALL_ATTENTION_FUNCTIONS
        self.setting=None;self.probe=False;self.probe_scores={}
    def install(self):qwen.ALL_ATTENTION_FUNCTIONS=self
    def uninstall(self):qwen.ALL_ATTENTION_FUNCTIONS=self.original
    def get_interface(self,name,fallback):
        original=self.original.get_interface(name,fallback)
        def wrapped(module,query,key,value,attention_mask,**kwargs):
            block=module.layer_idx+1
            if self.probe:
                assert query.shape[-2]==key.shape[-2]==200
                kk=qwen.repeat_kv(key,module.num_key_value_groups)
                scores=query.float()@kk.float().transpose(2,3)*kwargs['scaling']
                future=torch.arange(200,device=query.device)[None,:]>torch.arange(200,device=query.device)[:,None]
                scores=scores.masked_fill(future,-torch.inf)
                if attention_mask is not None:scores=scores+attention_mask.float()
                probs=scores.softmax(-1)
                qi=torch.arange(50,200,device=query.device);ki=qi+1-50
                self.probe_scores[block]=probs[0,:,qi,ki].mean(-1).detach().cpu()
            setting=self.setting;mask=attention_mask
            if setting is not None and block in setting['heads']:
                assert query.shape[-2]==1
                qpos=key.shape[-2]-1;start=setting['loop_start'];period=setting['period']
                phase=list(range(qpos+1-period,start-1,-period))
                if setting['mode']=='sham':positions=[]
                elif setting['mode']=='loop':positions=list(range(start,qpos))
                elif setting['mode']=='phase':positions=phase
                elif setting['mode']=='other_phase':
                    rng=random.Random(setting['seed'])
                    positions=[i+rng.randrange(1,period-1) for i in phase]
                else:raise ValueError(setting['mode'])
                assert len(positions)==len(set(positions)) and all(0<i<qpos for i in positions)
                if mask is None:mask=torch.zeros((1,query.shape[1],1,key.shape[-2]),device=query.device,dtype=query.dtype)
                else:mask=mask.expand(1,query.shape[1],1,key.shape[-2]).clone()
                for head in setting['heads'][block]:mask[:,head,:,positions]=-torch.inf
                actual=torch.isneginf(mask[0,:,0]).sum(-1).cpu().tolist()
                expected=[len(positions) if h in setting['heads'][block] else 0 for h in range(28)]
                assert actual==expected
                setting['calls'][block]=setting['calls'].get(block,0)+1
                setting['masks'].setdefault(qpos,{'query_position':qpos,'blocked':sorted(positions)})
            return original(module,query,key,value,mask,**kwargs)
        return wrapped

    @contextmanager
    def use(self,heads,mode,start,period,seed=None):
        assert self.setting is None
        setting={'heads':heads,'mode':mode,'loop_start':start,'period':period,
            'seed':seed,'calls':{},'masks':{}}
        self.setting=setting
        try:yield setting
        finally:self.setting=None


def select(scores,k):
    vals,flat=scores.flatten().topk(k)
    candidates=[{'block':int(i)//28+1,'head_zero_based':int(i)%28,'score':float(v)} for i,v in zip(flat,vals)]
    heads={}
    for r in candidates:heads.setdefault(r['block'],[]).append(r['head_zero_based'])
    return candidates,heads


def matched_random(heads,seed):
    result={}
    for block,target in heads.items():
        available=sorted(set(range(28))-set(target))
        assert len(available)>=len(target),'Cannot form disjoint layer-matched controls'
        result[block]=random.Random(seed+block*100003).sample(available,len(target))
    return result
