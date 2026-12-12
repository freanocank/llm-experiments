"""Replay a single O16 component with the recipient's own pre-token layer caches.

Interventions are native BF16 values, one-based decoder layer and head IDs.
For a head, splice the 256 coordinates after gating and before o_proj. Downstream
modules run normally from the earliest affected layer, with every subsequent
replacement using the unmodified donor. No retraining or approximated readout.
"""
from copy import deepcopy
import hashlib
import json
import sys
import time
import numpy as np
from policy import Local,DIR,PREFIX,choose
FULL=tuple(range(4,33,4))

def bits(v):
    import mlx.core as mx
    assert v.dtype==mx.bfloat16 and v.shape[:2]==(1,1)
    return np.asarray(v.view(mx.uint16),dtype='<u2').reshape(-1).copy()

def fingerprint(v):
    return hashlib.sha256(v.tobytes()).hexdigest()

class Replay:
    def __init__(self):
        self.local=Local()
        self.lm=self.local.model.language_model
        assert self.lm.args.tie_word_embeddings
        self.net=self.lm.model
        self.layers=self.net.layers
        assert len(self.layers)==32
        self.depth={id(layer):i for i,layer in enumerate(self.layers,1)}
        self.out={id(layer.self_attn.o_proj):i for i,layer in enumerate(self.layers,1) if not layer.is_linear}
        self.ff={id(self.layers[i-1].mlp):i for i in FULL}
        assert tuple(self.out.values())==FULL
        self.classes=(type(self.layers[0]),type(self.layers[3].self_attn.o_proj),type(self.layers[0].mlp))
        self.orig=tuple(t.__call__ for t in self.classes)
        self.pos=-1
        self.mode='base'

    def __enter__(self):
        import mlx.core as mx
        block,project,feed=self.orig
        def decoder(layer,x,**kw):
            i=self.depth[id(layer)]
            if i==1 and self.mode=='base':
                self.pos+=1
            if self.mode=='base' and self.pos==16:
                self.state[i]=x,deepcopy(kw)
            z=block(layer,x,**kw)
            if self.pos==16 and i in FULL:
                z=self.site(i,'residual',z)
            return z

        def out(proj,x):
            i=self.out.get(id(proj))
            if self.pos!=16 or i is None:
                return project(proj,x)
            assert x.shape==(1,1,4096)
            if self.mode=='base':
                self.saved[i,'heads']=x
            elif i in self.heads:
                h=self.heads[i]
                start=256*(h-1)
                piece=self.site(i,'h%02d'%h,x[...,start:start+256])
                x=mx.concatenate((x[...,:start],piece,x[...,start+256:]),axis=-1)
            return self.site(i,'attn',project(proj,x))

        def mlp(layer,x):
            z=feed(layer,x)
            if self.pos==16 and id(layer) in self.ff:
                z=self.site(self.ff[id(layer)],'mlp',z)
            return z

        for cls,fn in zip(self.classes,(decoder,out,mlp),strict=True):
            cls.__call__=fn
        return self

    def __exit__(self,*err):
        for cls,fn in zip(self.classes,self.orig,strict=True):
            cls.__call__=fn

    def site(self,i,name,x):
        k=i,name
        if self.mode=='base':
            assert k not in self.saved
            self.saved[k]=x
        elif k in self.targets:
            assert k not in self.taps
            if name.startswith('h'):
                start=(int(name[1:])-1)*256
                new=self.donor[i,'heads'][...,start:start+256]
            else:
                new=self.donor[k]
            assert new.shape==x.shape and new.dtype==x.dtype
            self.taps[k]=(x,new)
            return new
        return x

    def base(self,r):
        self.mode='base'
        self.saved={}
        self.state={}
        self.pos=-1
        row=self.local.forward(r['input_ids'])
        assert self.pos==16 and len(self.state)==32 and len(self.saved)==32
        assert all(r[t]==row[t] for t in ('prefix_ids','action','logits','top_id','top')),(row,r['logits'])
        return self.state,self.saved

    def run(self,recipient,donor,targets):
        import mlx.core as mx
        self.mode='patch'
        self.taps={}
        self.donor=donor
        self.targets=set(targets)
        self.heads={i:int(k[1:]) for i,k in targets if k.startswith('h')}
        first=min(i for i,_ in targets)
        x=recipient[first][0]
        for i in range(first,33):
            x=self.layers[i-1](x,**deepcopy(recipient[i][1]))
        z=self.net.embed_tokens.as_linear(self.net.norm(x))[0,-1]
        best=int(mx.argmax(z).item())
        logits={d:float(z[t].item()) for d,t in DIR.items()}
        assert set(self.taps)==self.targets,self.taps.keys()
        events=[]
        for (i,k),(old,new) in self.taps.items():
            a,b=bits(old),bits(new)
            events.append(dict(layer=i,site=k,before=fingerprint(a),after=fingerprint(b)))
        return dict(logits=logits,action=choose(logits),top_id=best,top=self.local.tok.decode([best]),
                    top_logit=float(z[best].item()),events=events)

