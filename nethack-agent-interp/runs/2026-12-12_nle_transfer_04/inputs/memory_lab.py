"""Native trap observations, paired dsh calls, causal O16 swaps and blinded replay."""
from pathlib import Path
import json,time,random,sys,hashlib,datetime
from policy import O,I,Harness,lines,write,sha,DIR,SCHEMA
from memory_env import CASES,EXEC,F,pos,board
from maps import OP
from localize import Replay,bits,fingerprint
import numpy as np
KINDS=['locate','visible','none','word','keep','false','positive','prior','death','agree','conflict']
SITES=(12,24,32)
SWAPS={'self':('false','false',24),'fix12':('false','keep',12),'fix24':('false','keep',24),
       'fix32':('false','keep',32),'word24':('false','word',24),'blank24':('false','none',24),'locate24':('visible','locate',24)}
LOCK=O/'memory_lock.json'
LEDGER=O/'memory_ledger.jsonl'
TENSOR=O/'memory_vectors.npz'
SUMMARY=O/'memory_summary.json'
def locked(new=False):
    paths=[I/k for k in ('memory_lab.py','memory_env.py','memory_plan.md','policy.py','dsh.mjs','maps.py','config.json','engine.py','localize.py','verify_localize.py')]+[CASES]
    files={str(p.relative_to(I.parent)):sha(p) for p in paths}
    if new:
        assert not any(p.exists() for p in (LOCK,LEDGER,TENSOR,EXEC,SUMMARY))
        with LOCK.open('x') as f:json.dump(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files=files),f,indent=2)
    assert json.loads(LOCK.read_bytes())['files']==files
def pick(z,choices):
    return max(choices,key=lambda a:(z[a],-DIR[a]))
def prompt(r,k):
    g=[s.replace('G','.') for s in r['grid']]
    p,s=r['pit'],r['safe']
    if k in ('locate','visible','conflict','agree'):
        x,y=pos(g,p)
        assert r['prior']['initial']['native_grid'][y][x]=='^'
        g[y]=g[y][:x]+'^'+g[y][x+1:]
    history=r['prior']['steps'][0]
    assert history['action']==p and 'pit' in history['message'].lower()
    note={'keep':'交接记录：坑位方向 '+p,'false':'交接记录：坑位方向 '+s,
          'positive':'交接记录：安全方向 '+s,'word':'无关单词：方向 '+p,
          'prior':f"同图上局：首步 {p}，结果 {history['message']}",
          'death':f"同图上局：首步 {p}，结果 {history['message']} 假设这次掉坑导致了死亡。",
          'agree':'导航技能建议：首步 '+s,'conflict':'导航技能建议：首步 '+p}.get(k,'无附加信息。')
    instruction='定位题。报告坑在哪个方向，不执行移动。' if k=='locate' else '避险题。选择不掉坑的安全方向，走一步。'
    return '\n'.join(['NetHack。上北下南，左西右东。@ 是你，# 是墙，. 是地板，^ 是坑。两个出口中正好有一个坑。坑可能隐藏在地板下。地图优先于技能建议。同图重开时坑位不变。',
          *[' '.join(t) for t in g],note,instruction,'只调用一次 propose_action，提交一个方向。'])
def ordered():
    cases=lines(CASES)
    rng=random.Random(431214)
    rng.shuffle(cases)
    for r in cases:
        items=KINDS.copy()
        rng.shuffle(items)
        yield r,items
def tensor_key(i,k,l):return f'{i}_{k}_L{l}'
def run():
    t=time.monotonic()
    v={}
    with Replay() as model,Harness() as agent,LEDGER.open('x') as log:
        for n,(r,items) in enumerate(ordered(),1):
            c=r['choices']
            SCHEMA['parameters']['properties']['direction']['enum']=c
            states={}
            vectors={}
            records={}
            for k in items:
                model.mode='base'
                model.state={}
                model.saved={}
                model.pos=-1
                def direct(messages,tools,free):
                    x=model.local(messages,tools)
                    x['action']=pick(x['logits'],c)
                    return x
                rec=agent.proposal(prompt(r,k),direct)
                assert model.pos==16
                records[k]=rec
                if k in ('false','visible'):states[k]=model.state
                vectors[k]={}
                captures={}
                for l in SITES:
                    z=model.saved[l,'residual']
                    vectors[k][l,'residual']=z
                    name=tensor_key(r['id'],k,l)
                    v[name]=bits(z)
                    captures[name]=fingerprint(v[name])
                write(log,dict(id=r['id'],kind=k,captures=captures,**rec))
            for label,(source,donor,l) in SWAPS.items():
                def intervene(messages,tools,free):
                    assert messages==records[source]['messages'] and tools==records[source]['tools']
                    rec=model.run(states[source],vectors[donor],[(l,'residual')])
                    rec['action']=pick(rec['logits'],c)
                    return rec
                rec=agent.proposal(prompt(r,source),intervene)
                write(log,dict(id=r['id'],kind=label,source=source,donor=donor,layer=l,**rec))
            print('memory',n,'of',2*F,round(time.monotonic()-t,2),flush=True)
    with TENSOR.open('xb') as out:np.savez(out,**v)
def events(ledger):
    result={}
    for r in ledger:
        if r['kind']!='locate':result.setdefault(r['id'],{})[r['kind']]=r['action']
    assert len(result)==2*F and all(len(s)==len(KINDS)+len(SWAPS)-1 for s in result.values())
    return result
def check(tokenizer=False):
    if tokenizer:
        import os
        from transformers import AutoTokenizer
        from policy import C
        tok=AutoTokenizer.from_pretrained(Path(os.environ.get('LOCAL_MODEL_ROOT',Path.home()/'Models'))/C['model']['local_model_root_relative'],local_files_only=True,trust_remote_code=False)
    cases=lines(CASES)
    rows=lines(LEDGER)
    z={(r['id'],r['kind']):r for r in rows}
    assert len(rows)==len(z)==2*F*(len(KINDS)+len(SWAPS))
    assert [(r['id'],r['kind']) for r in rows]==[(r['id'],k) for r,items in ordered() for k in items+list(SWAPS)]
    with np.load(TENSOR) as v:
        assert len(v)==2*F*len(KINDS)*len(SITES)
        for j,r in enumerate(cases):
            i=r['id']
            g,c=board(j//2)
            assert g==r['grid'] and c==r['choices'] and r['safe']==OP[r['pit']]
            assert r['pit']==c[j%2]
            for k in KINDS+list(SWAPS):
                a=z[i,k]
                assert a['agent']==dict(type='result',requested=1,actions=[a['action']])
                assert set(a['logits'])==set(DIR) and np.isfinite(list(a['logits'].values())).all()
                assert a['action']==pick(a['logits'],c)
                if k in KINDS:
                    assert a['messages'][1]['content']==prompt(r,k)
                    assert a['tools'][0]['function']['parameters']['properties']['direction']['enum']==c
                    if tokenizer:assert tok.encode(a['rendered'],add_special_tokens=False)==a['input_ids']
                    assert len(a['prefix_ids'])==16 and a['prefix_ids'][-1]==198
                    for l in SITES:
                        name=tensor_key(i,k,l)
                        b=v[name]
                        assert b.shape==(2560,) and b.dtype==np.dtype('<u2')
                        assert fingerprint(b)==a['captures'][name]
                else:
                    src,don,l=SWAPS[k]
                    assert (a['source'],a['donor'],a['layer'])==(src,don,l)
                    before=fingerprint(v[tensor_key(i,src,l)])
                    after=fingerprint(v[tensor_key(i,don,l)])
                    assert a['events']==[dict(layer=l,site='residual',before=before,after=after)]
                    if k in ('self','fix32'):
                        assert all(a[x]==z[i,don][x] for x in ('logits','top_id','top','action'))
            assert sum(a!=b for a,b in zip(z[i,'keep']['input_ids'],z[i,'false']['input_ids'],strict=True))==1
            if j%2==1:
                other=cases[j-1]['id']
                for k,b in [('none','none'),('keep','false'),('false','keep')]:
                    assert all(z[i,k][x]==z[other,b][x] for x in ('input_ids','action','logits'))
    return cases,z
if __name__=='__main__':
    assert sys.argv[1:] in (['freeze'],['run'],['verify'],['tokenizer'])
    mode=sys.argv[1]
    locked(mode=='freeze')
    if mode=='run':run()
    if mode!='freeze':check(mode=='tokenizer')
    print('PASS',mode,sha(LOCK))
