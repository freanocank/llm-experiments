"""Exploratory cross-format test of *unchanged* single-G direction probes.

--freeze locks the supplementary code, without opening any binding outputs.
--create replays recorded input IDs through policy.Local.forward once per row.
No arguments verifies the archive, including all fitted scores, without a model.
"""
import argparse
import datetime
import json
import statistics
import time
import probe as p  # Sets local BLAS thread counts before NumPy loads.
import numpy as np
import lock
import policy
import study
from verify_transfer import unpack, vector_hash, prompt_hash

ROOT, OUT = p.RUN,p.OUT
FROZEN=ROOT/'binding-probe-lock.json'
ARCHIVE=OUT/'binding_vectors.npz'
REPORT=OUT/'binding_probe.json'
SOURCE=OUT/'binding.jsonl'
# Group by *display* (map, position of G) then instruction, not by target.
ITEMS=tuple((i,g,m) for i,g in p.ROWS for m in ('G','X'))
SITES={(24,16):'L24_O16',(24,10):'L24_O10',(32,16):'L32_O16'}
assert tuple(SITES.values())==p.SITES and len(policy.PREFIX)==16
assert tuple(sorted(policy.DIR,key=policy.DIR.get))==p.DIRS

def save(path,obj):
    with path.open('x') as fp:
        print(json.dumps(obj,ensure_ascii=False,allow_nan=False,indent=2),file=fp)

def read(path):
    return json.loads(path.read_bytes())

def check_lock(freeze):
    lock.check()
    lock.extra('probe',False)
    lock.extra('transfer',False)
    plan='binding-probe-plan-lock.json'
    for name,h in read(ROOT/plan)['files'].items():
        assert p.sha(ROOT/name)==h,name
    names=['inputs/binding_probe.py',plan,'inputs/binding-probe-plan.md','freeze.json',
           'probe-lock.json','transfer-lock.json','outputs/probe.json']
    files={name:p.sha(ROOT/name) for name in names}
    if freeze:
        assert not ARCHIVE.exists() and not REPORT.exists()
        save(FROZEN,dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files=files))
    assert read(FROZEN)['files']==files
    print('PASS binding-probe lock',p.sha(FROZEN))

def load_records():
    actual=policy.lines(SOURCE)
    expected={(a['id'],a['goal'],a['mark']):q for a,q in study.trials('binding')}
    records={}
    assert len(actual)==len(expected)==len(ITEMS)==384
    for row in actual:
        i,d,m=row['id'],row['goal'],row['mark']
        g=d if m=='G' else study.OPP[d]
        key=(i,g,m)
        assert key not in records
        assert row['messages']==[dict(role='system',content='你是一个游戏助手。请按用户要求选择下一步。'),
                                 dict(role='user',content=expected[i,d,m])]
        assert row['tools']==[dict(type='function',function=policy.SCHEMA)]
        assert row['prefix_ids']==policy.PREFIX and policy.choose(row['logits'])==row['action']
        records[key]=row
    assert set(records)==set(ITEMS)
    for i,g in p.ROWS:
        a,b=(records[i,g,m] for m in ('G','X'))
        q,r=(x['messages'][1]['content'] for x in (a,b))
        assert q.replace('只有 G 是目标','只有 X 是目标')==r
        assert sum(x!=y for x,y in zip(a['input_ids'],b['input_ids'],strict=True))==1
    return records

def vkey(item,site):
    return '_'.join((*item,site))

def replay(records):
    import mlx.core as mx
    local=policy.Local()
    assert mx.metal.is_available() and mx.default_device().type==mx.gpu
    layers=local.model.language_model.model.layers
    depth={id(layer):j for j,layer in enumerate(layers,1)}
    cls=type(layers[0])
    assert len(depth)==32 and all(type(layer) is cls for layer in layers)
    original=cls.__call__
    vectors={}
    start=time.monotonic()

    def hook(layer,*a,**kw):
        z=original(layer,*a,**kw)
        layer_no=depth[id(layer)]
        pos=counts[layer_no]  # Prefill = 0; single-token calls = 1..16.
        counts[layer_no]+=1
        assert z.shape==(1,len(row['input_ids']) if pos==0 else 1,2560)
        site=SITES.get((layer_no,pos))
        if site is not None:
            k=vkey(item,site)
            assert z.dtype==mx.bfloat16 and k not in vectors
            vectors[k]=np.asarray(z.view(mx.uint16),dtype='<u2').reshape(2560).copy()
        return z

    cls.__call__=hook
    try:
        for n,item in enumerate(ITEMS,1):
            row=records[item]
            rendered=local.proc.apply_chat_template(row['messages'],tools=row['tools'],
                tokenize=False,chat_template=local.tpl,add_generation_prompt=True,enable_thinking=False)
            assert rendered==row['rendered']
            assert local.tok.encode(rendered,add_special_tokens=False)==row['input_ids']
            counts=dict.fromkeys(depth.values(),0)
            result=local.forward(row['input_ids'])
            assert set(counts.values())=={17} and len(vectors)==3*n
            assert set(result)=={'logits','action','top_id','top','prefix_ids'}
            assert result=={k:row[k] for k in result},(item,result['logits'],row['logits'])
            if n%32==0: print('Exact replays',n,'of 384',round(time.monotonic()-start,2),flush=True)
    finally:
        cls.__call__=original
    with ARCHIVE.open('xb') as f:
        np.savez(f,**vectors)

def fit_transfer(site,single,dual,ref):
    # The only fitted quantities use 160 single-G rows. No intercept shift,
    # standardization, centering across display pairs, or adaptation to dual inputs.
    y,fold,_=p.design()
    scores=np.full((384,4),np.nan)
    dual_fold=fold.repeat(2)
    assert list(dual_fold)==[int(i[1:])%6 for i,g,m in ITEMS]
    for k in range(6):
        train=fold!=k
        test=fold==k
        new=dual_fold==k
        assert train.sum()==160 and test.sum()==32 and new.sum()==64
        assert not ({p.ROWS[j][0] for j in np.flatnonzero(train)} &
                    {ITEMS[j][0] for j in np.flatnonzero(new)})
        mu=single[train].mean(0)
        z=single[train]-mu
        lbl=np.eye(4)[y[train]]
        intercept=lbl.mean(0)
        gram=z@z.T
        reg=np.trace(gram)/len(z)
        assert reg>0 and np.all(intercept==.25)
        np.testing.assert_allclose(reg,ref['train_lambda_by_fold'][k],rtol=1e-10,atol=1e-10)
        w=z.T@np.linalg.solve(gram+reg*np.eye(len(z)),lbl-intercept)
        old=(single[test]-mu)@w+intercept
        for j,v in zip(np.flatnonzero(test),old,strict=True):
            row=ref['predictions'][j]
            assert (row['id'],row['goal'])==p.ROWS[j] and row['test_fold']==k
            np.testing.assert_allclose(v,[row['scores'][d] for d in p.DIRS],rtol=1e-10,atol=1e-10)
            assert decide(v,p.EPS)[0]==row['prediction']
        scores[new]=(dual[new]-mu)@w+intercept
    assert np.isfinite(scores).all()
    return scores

def decide(v,tol):
    top=v>=max(v)-tol
    return p.DIRS[top.argmax()],bool(top.sum()>1)

def describe(scores,tol):
    pred=[]
    for (i,g,m),v in zip(ITEMS,scores,strict=True):
        x=study.OPP[g]
        goal=g if m=='G' else x
        pick,tied=decide(v,tol)
        a=dict(zip(p.DIRS,v.tolist()))
        pred.append(dict(id=i,display_G=g,display_X=x,mark=m,goal=goal,test_fold=int(i[1:])%6,
                         prediction=pick,correct=pick==goal,tied=tied,scores=a,
                         follows='G' if pick==g else 'X' if pick==x else 'other',
                         G_minus_X=a[g]-a[x]))
    def aggregate(rows):
        return dict(n=len(rows),correct=sum(r['correct'] for r in rows),
                    tied=sum(r['tied'] for r in rows),
                    follows={m:sum(r['follows']==m for r in rows) for m in ['G','X','other']},
                    mean_G_minus_X=statistics.fmean(r['G_minus_X'] for r in rows))
    pairs=[]
    for a,b in zip(pred[::2],pred[1::2],strict=True):
        pairs.append(dict(id=a['id'],display_G=a['display_G'],
            both_correct=a['correct'] and b['correct'],changed=a['prediction']!=b['prediction'],
            always_G=a['follows']==b['follows']=='G',always_X=a['follows']==b['follows']=='X',
            reversed=a['follows']=='X' and b['follows']=='G',
            delta=a['G_minus_X']-b['G_minus_X']))
    paired={k:sum(r[k] for r in pairs) for k in ('both_correct','changed','always_G','always_X','reversed')}
    paired.update(n=len(pairs),mean_delta=statistics.fmean(r['delta'] for r in pairs),
                  positive_delta=sum(r['delta']>tol for r in pairs))
    return dict(overall=aggregate(pred),ask_G=aggregate(pred[::2]),ask_X=aggregate(pred[1::2]),
                paired=paired,predictions=pred,pairs=pairs)

def compute(records):
    archived=read(OUT/'probe.json')
    for name,h in archived['input_sha256'].items():
        assert p.sha(OUT/name)==h
    single,_=p.features()
    inputs={f.name:p.sha(f) for f in (SOURCE,ARCHIVE,OUT/'probe.json')}
    captures=[]
    blocks={s:[] for s in p.SITES}
    with np.load(ARCHIVE,allow_pickle=False) as vectors:
        assert sorted(vectors.files)==sorted(vkey(it,s) for it in ITEMS for s in p.SITES)
        for item in ITEMS:
            row=records[item]
            hashes={}
            for site in p.SITES:
                k=vkey(item,site)
                v=vectors[k]
                hashes[k]=vector_hash(v)
                blocks[site].append(unpack(v))
            captures.append(dict(id=item[0],display_G=item[1],mark=item[2],
                input_ids_sha256=prompt_hash(row['input_ids']),hashes=hashes,
                logits=row['logits'],top_id=row['top_id'],top=row['top'],action=row['action']))
    reports={}
    for site in p.SITES:
        scores=fit_transfer(site,single[site],np.stack(blocks[site]),archived['readouts'][site])
        reports[site]=describe(scores,p.EPS)
    logits=np.array([[records[it]['logits'][d] for d in p.DIRS] for it in ITEMS])
    raw=describe(logits,0)
    assert all(r['prediction']==records[it]['action'] for it,r in zip(ITEMS,raw['predictions'],strict=True))
    return dict(lock_sha256=p.sha(FROZEN),inputs=inputs,method=read(ROOT/'binding-probe-plan-lock.json'),
        units='48 maps, 192 displays (four G positions per map), 384 instructions. No dual-marker training.',
        scores='Four ridge scores for probes; original four conditional logits for the raw policy. Delta = (score(G position)-score(X position)) when asked G minus the same difference when asked X. Positive delta uses tie tolerance. Absolute scales differ across readouts.',
        replay='One policy.Local.forward per archived prompt on creation. Exact equality required for all four logits, choice, vocabulary winner and prefix. Offline check refits all single-G probes and reconstructs the reports from stored BF16 captures.',
        single_G_checked_per_site=192,replays=384,captures=captures,readouts=reports,raw_policy=raw)

def verify(actual,saved):
    # Recorded BF16 values, original logits and categorical results require exact equality.
    # Allow tiny numerical solver variation in ridge scores only.
    def walk(a,b):
        if isinstance(a,dict):
            assert a.keys()==b.keys()
            for k,v in a.items():walk(v,b[k])
        elif isinstance(a,list):
            for v,w in zip(a,b,strict=True):walk(v,w)
        elif type(a) is float:
            assert abs(a-b)<=1e-10+1e-10*abs(a)
        else:assert a==b
    walk(actual.pop('readouts'),saved.pop('readouts'))
    assert actual==saved

def main():
    if not __debug__: raise SystemExit('Assertions required')
    parser=argparse.ArgumentParser()
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--freeze',action='store_true')
    group.add_argument('--create',action='store_true')
    args=parser.parse_args()
    check_lock(args.freeze)
    if args.freeze:return
    records=load_records()
    if args.create:
        assert not ARCHIVE.exists() and not REPORT.exists()
        replay(records)
    report=compute(records)
    if args.create:save(REPORT,report)
    for name,r in {**report['readouts'],'raw':report['raw_policy']}.items():
        print(name,r['overall'],r['ask_G']['correct'],r['ask_X']['correct'],r['paired'])
    verify(report,read(REPORT))
    print('PASS cross-format readouts')

if __name__=='__main__':main()
