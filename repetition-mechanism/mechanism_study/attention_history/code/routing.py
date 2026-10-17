"""Exact attention-position interventions; preserve original SDPA computation."""
from __future__ import annotations

from contextlib import contextmanager
import random

import torch
from transformers.models.qwen2 import modeling_qwen2 as qwen

SEEDS=[619,1237,2027]
GROUPS={'early':list(range(1,8)),'mid1':list(range(8,15)),
        'mid2':list(range(15,22)),'late':list(range(22,29)),'all':list(range(1,29))}


def blocked_positions(mode, loop_start, period, query_pos, seed=None):
    """Only historical positions, never the current token or position zero."""
    history=list(range(loop_start,query_pos))
    count=len(history)
    assert loop_start>0 and count<loop_start
    if mode in {'native','transparent','zero_mask'}:return [],[]
    if mode=='loop':return history,[]
    if mode=='prefix_recent':return list(range(loop_start-count,loop_start)),[]
    if mode=='prefix_random':
        choices=list(range(1,loop_start))
        random.Random(seed).shuffle(choices)
        return sorted(choices[:count]),[]
    phase=list(range(query_pos+1-period,loop_start-1,-period))
    if mode=='restore_phase':keep=phase
    elif mode=='restore_random':
        rng=random.Random(seed)
        keep=[pos+rng.randrange(1,period-1) for pos in phase]
    else:raise ValueError(mode)
    assert len(keep)==len(set(keep))==len(phase)
    assert set(keep).issubset(history)
    if mode=='restore_random':assert not set(keep).intersection(phase)
    return sorted(set(history)-set(keep)),sorted(keep)


class AttentionRouter:
    def __init__(self):
        self.original=qwen.ALL_ATTENTION_FUNCTIONS
        self.active=None
        self.observed=[]

    def install(self):qwen.ALL_ATTENTION_FUNCTIONS=self
    def uninstall(self):qwen.ALL_ATTENTION_FUNCTIONS=self.original

    def get_interface(self,name,fallback):
        original=self.original.get_interface(name,fallback)
        def wrapped(module,query,key,value,attention_mask,**kwargs):
            setting=self.active
            if setting is None:return original(module,query,key,value,attention_mask,**kwargs)
            assert query.shape[-2]==1, 'Interventions only after prefix cache is built'
            block=module.layer_idx+1
            qpos=key.shape[-2]-1
            mode=setting['mode']
            mask=attention_mask
            if block in setting['blocks'] and mode not in {'native','transparent'}:
                positions,keep=blocked_positions(mode,setting['loop_start'],setting['period'],qpos,setting['seed'])
                if mask is None:
                    mask=torch.zeros((1,1,1,key.shape[-2]),device=query.device,dtype=query.dtype)
                else:
                    assert mask.dtype!=torch.bool
                    mask=mask.clone()
                if positions:mask[...,positions]=-torch.inf
                assert not torch.isneginf(mask[...,-1]).any()
                setting['calls'][block]=setting['calls'].get(block,0)+1
                setting['masks'].setdefault(qpos,{'query_position':qpos,'blocked':positions,'restored':keep})
            if setting['observe']:
                expanded=qwen.repeat_kv(key,module.num_key_value_groups)
                scores=torch.matmul(query.float(),expanded.float().transpose(2,3))*kwargs['scaling']
                if mask is not None:scores=scores+mask.float()
                probs=scores.softmax(-1)[0,:,0]
                start=setting['loop_start'];period=setting['period']
                phase=list(range(qpos+1-period,start-1,-period))
                token_ids=setting['history_ids']
                assert len(token_ids)==qpos+1
                newline=[i for i,t in enumerate(token_ids) if t in setting['newline_ids']]
                fields=[probs[:,:start].sum(-1),probs[:,start:qpos].sum(-1),probs[:,qpos],
                        probs[:,phase].sum(-1),probs[:,newline].sum(-1) if newline else probs[:,0]*0]
                self.observed.append({'block':block,'qpos':qpos,
                    'region_sizes':[start,qpos-start,1,len(phase),len(newline)],
                    'masses':torch.stack(fields,-1).detach().cpu()})
                del expanded,scores,probs
            return original(module,query,key,value,mask,**kwargs)
        return wrapped

    @contextmanager
    def use(self,mode,blocks,loop_start,period,seed=None,observe=False,history_ids=None,newline_ids=None):
        assert self.active is None
        setting={'mode':mode,'blocks':set(blocks),'loop_start':loop_start,'period':period,'seed':seed,
            'observe':observe,'history_ids':history_ids,'newline_ids':newline_ids,'calls':{},'masks':{}}
        self.active=setting
        try:yield setting
        finally:self.active=None

    @staticmethod
    def summary(setting):
        return {'calls':setting['calls'],'masks':list(setting['masks'].values())}
