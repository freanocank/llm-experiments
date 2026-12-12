"""Cross-check dsh, token order, native vectors and old-to-new transfer."""
import json,sys
from collections import Counter
import numpy as np
from policy import O,DIR,lines,choose,SCHEMA
from layouts import PREV
from transfer import sha,unpack,fit,scores,ridge,freeze,fingerprint,FULL
from maps import OP,point
import replica04 as rep
def readv(x):
    assert x.dtype.str in ('<u2','<f4')
    z=x.astype(float) if x.dtype.str=='<f4' else unpack(x)
    assert np.isfinite(z).all()
    return z
def pred(z):
    return [choose(dict(zip(DIR,v))) for v in z]
def yhot(rows,k):
    return np.eye(4)[[list(DIR).index(r[k]) for r in rows]]
def by_order(rows):
    return sorted(rows,key=lambda r:r['id'])
def blocked(rows,x,label):
    """Four-fold split, paired camera positions and every edit stay together."""
    ids=np.array([int(r['family'][1:]) for r in rows])
    folds=ids//4%4
    y=yhot(rows,label)
    out=np.zeros_like(y)
    for k in range(4):
        a=folds!=k
        assert len(set(ids[a]))==24 and not set(ids[a])&set(ids[~a])
        out[~a]=scores(ridge(x[a],y[a]),x[~a])
    return pred(out)
def summarize(rows,choices):
    allrows={r['id']:r for r in rows}
    acts={r['id']:d for r,d in zip(rows,choices,strict=True)}
    out={}
    for k in ['center','offset']:
        q=[r for r in rows if r['condition']==k]
        assert len(q)==128
        hit=lambda i:acts[i]==allrows[i]['optimal']
        edges=[(r['id'],r['id'].rsplit('_',1)[0]+'_'+str(int(r['id'][-1])^2)) for r in q if int(r['id'][-1])<2]
        shams=[(r['id'],r['id'].rsplit('_',1)[0]+'_'+str(int(r['id'][-1])^1)) for r in q if int(r['id'][-1])%2==0]
        assert len(edges)==len(shams)==64
        for pairs,mask in ((edges,2),(shams,1)):
            assert len({i for pair in pairs for i in pair})==128
            for a,b in pairs:
                x,y=allrows[a],allrows[b]
                assert x['condition']==y['condition']==k and x['family']==y['family']
                assert int(a[-1])^int(b[-1])==mask
                assert (x['optimal']!=y['optimal'])==(mask==2)
        out[k]=dict(n=len(q),correct=sum(hit(r['id']) for r in q),goal=sum(acts[r['id']]==r['goal'] for r in q),
            actions=dict(Counter(acts[r['id']] for r in q)),both=sum(hit(a) and hit(b) for a,b in edges),
            key_change=sum(acts[a]!=acts[b] for a,b in edges),sham_change=sum(acts[a]!=acts[b] for a,b in shams))
    out['translation_change']=sum(acts[i]!=acts['o'+i[1:]] for i in acts if i[0]=='c')
    out['choices']=acts
    return out
def model_data(tag,rows,tokenizer=False):
    if tag=='4B':
        archive=O/'transfer.npz'
        old=PREV/'states.npz'
        suffix='_L24'
    else:
        data,archive,meta,_=rep.paths(tag)
        info=json.loads(meta.read_bytes())
        for p in (data,archive,O/'transfer.jsonl',rep.ROOT/'inputs/replica04.py'):
            assert sha(p)==info['sha256'][p.name]
        if tokenizer:
            from transformers import AutoTokenizer
            assert info['local_sha256']==rep.local_files(tag)
            tok=AutoTokenizer.from_pretrained(rep.model_dir(tag),local_files_only=True)
        new=by_order(lines(data))
        assert len(new)==256
        for r,q in zip(rows,new,strict=True):
            assert all(r[k]==q[k] for k in rep.KEYS)
            if tokenizer:
                result=rep.tokenize(tok,r)
                assert all(result[k]==q[k] for k in result)
            assert q['prefix_ids']==rep.PREFIX and q['candidate_ids']==rep.TOKENS
            assert q['action']==min(rep.TOKENS,key=lambda d:(-q['logits'][d],rep.TOKENS[d]))
            assert q['top_logit']>=max(q['logits'].values())
        rows=new
        old=PREV/('replicate_'+rep.SPECS[tag][0]+'_vectors.npz')
        suffix='_L21'
    with np.load(archive) as vec:
        assert len(vec)==256*(len(FULL) if tag=='4B' else 1)
        for r in rows:
            k=r['id']+suffix
            assert fingerprint(vec[k])==r['captures']['24' if tag=='4B' else k]
        x=np.stack([readv(vec[r['id']+suffix]) for r in rows])
    train=by_order([r for r in lines(PREV/'test.jsonl') if r['condition']=='detour'])
    assert len(train)==128
    with np.load(old) as v:a=np.stack([readv(v[r['id']+suffix]) for r in train])
    out=dict(raw=summarize(rows,[r['action'] for r in rows]))
    for label in ['optimal','goal']:
        y=yhot(train,label)
        p=pred(scores(ridge(a,y),x))
        out['old_'+label]=summarize(rows,p)
        out['new_'+label]=summarize(rows,blocked(rows,x,label))
    out['direction_top']=sum(r['top_id'] in (DIR if tag=='4B' else rep.TOKENS).values() for r in rows)
    out['tie']=sum(list(r['logits'].values()).count(max(r['logits'].values()))>1 for r in rows)
    out['lengths']=sorted({len(r['input_ids']) for r in rows})
    out['logits_readout']=summarize(rows,blocked(rows,np.array([[r['logits'][d] for d in DIR] for r in rows]),'optimal'))
    if tag=='4B':
        with np.load(archive) as v:
            for depth in FULL:
                xx=np.stack([readv(v[r['id']+'_L'+str(depth)]) for r in rows])
                out['block_'+str(depth)]=summarize(rows,blocked(rows,xx,'optimal'))
        cells=np.stack([np.eye(4)[['.@G#'.index(s) for s in ''.join(r['grid'])]].ravel() for r in rows])
        out['cells']=summarize(rows,blocked(rows,cells,'optimal'))
        cross=(cells[:,None,:]*yhot(rows,'goal')[:,:,None]).reshape(len(rows),-1)
        out['interaction']=summarize(rows,blocked(rows,cross,'optimal'))
    return out
def main(create=False,tok=False):
    freeze()
    rows=by_order(lines(O/'transfer.jsonl'))
    assert len(rows)==256
    out={tag:model_data(tag,rows,tok) for tag in ('4B','1.5B','7B')}
    f=O/'replication.json'
    if create:
        with f.open('x') as fp:json.dump(out,fp,indent=2)
    assert json.loads(f.read_bytes())==out
    for model,obj in out.items():
        print('PASS',model,[(label,(a['center']['correct'],a['offset']['correct'],a['center']['goal']+a['offset']['goal'])) for label,a in obj.items() if isinstance(a,dict)])
if __name__=='__main__':
    assert sys.argv[1:] in (['create'],['verify'],['tokenizer'])
    main(sys.argv[1]=='create',sys.argv[1]=='tokenizer')
