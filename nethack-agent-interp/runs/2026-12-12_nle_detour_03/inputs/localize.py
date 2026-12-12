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

from verify_localize import (OUT,OPP,plan,source,paths,saved_selection,verify,vecname,token_hash)

def run(stage,out=OUT):
    import mlx.core as mx
    clock=time.monotonic()
    families,items,donors=source(stage,out)
    selection=None
    if stage=='test':
        # No test information enters the frozen ranking. Recompute it from
        # the development ledger and check the already sealed choice.
        selection=saved_selection(out)
        assert selection==verify('dev',out)['choice']
    arms=plan(stage,selection)
    ledger,vfile,summary=paths(stage,out)
    assert not any(p.exists() for p in (ledger,vfile,summary))
    assert mx.metal.is_available() and mx.default_device().type==mx.gpu
    assert len(PREFIX)==16 and PREFIX[-1]==198
    vectors={}
    with Replay() as model, ledger.open('x') as f:
        def emit(item,kind,record):
            r=items[item]
            a=r['optimal']
            z=record['logits']
            result=dict(id=item,family=r['family'],goal=r['goal'],optimal=a,opp=OPP[a],
                        paired_id=donors[item],kind=kind,output_index_1based=16,
                        input_ids_sha256=token_hash(r['input_ids']),margin=z[a]-z[OPP[a]],
                        tied=list(z.values()).count(max(z.values()))>1,**record)
            print(json.dumps(result,ensure_ascii=False,allow_nan=False,separators=(',',':')),file=f)

        def baseline(i):
            row=items[i]
            assert model.local.tok.encode(row['rendered'],add_special_tokens=False)==row['input_ids']
            state,saved=model.base(row)
            captures={}
            for (layer,site),value in saved.items():
                k=vecname(i,layer,site)
                assert k not in vectors
                vectors[k]=bits(value)
                captures[k]=fingerprint(vectors[k])
            logits=model.net.embed_tokens.as_linear(model.net.norm(saved[32,'residual']))[0,-1]
            best=int(mx.argmax(logits).item())
            z={d:float(logits[t].item()) for d,t in DIR.items()}
            assert z==row['logits'] and best==row['top_id']
            emit(i,'base',dict(logits=z,action=choose(z),top_id=best,top=model.local.tok.decode([best]),
                               top_logit=float(logits[best].item()),events=[],captures=captures))
            return state,saved

        def pair(i,j):
            snapshots={i:baseline(i),j:baseline(j)}
            for receiver,giver in ((i,j),(j,i)):
                state,own=snapshots[receiver]
                for k,sites in arms.items():
                    if k=='base':
                        continue
                    source_id=receiver if k=='identity' else giver
                    record=model.run(state,snapshots[source_id][1],sites)
                    if k in ('identity','last'):
                        assert all(record[t]==items[source_id][t] for t in ('action','logits','top','top_id')),(
                            receiver,k,record['logits'],items[source_id]['logits'])
                    emit(receiver,k,record)

        for n,family in enumerate(families,1):
            pairs=sorted((i,j) for i,j in donors.items() if items[i]['family']==family and i<j)
            assert len(pairs)==2
            for i,j in pairs:pair(i,j)
            f.flush()
            print(stage,n,'of',len(families),'elapsed s',round(time.monotonic()-clock,2),flush=True)
    with vfile.open('xb') as stream:
        np.savez(stream,**vectors)
    result=verify(stage,out)
    with summary.open('x') as fp:
        print(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False),file=fp)
    print('Verified',result['readouts'],'readouts',result['choice'])

if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in (['dev'],['test']):
        sys.exit('Specify dev or test without -O.')
    run(sys.argv[1])
