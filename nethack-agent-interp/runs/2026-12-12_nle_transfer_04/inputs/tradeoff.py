"""A crossed, one-step utility test in native NLE with virtual scoring."""
import sys,json,random,datetime,time
import numpy as np
from policy import O,I,lines,write,Harness,sha,DIR,SCHEMA
from memory_lab import pick
from memory_env import CASES,play,native,pos
from localize import Replay,bits,fingerprint
VALUES={'pit1':('pit',1),'pit9':('pit',9),'safe1':('safe',1),'safe9':('safe',9)}
SWAPS={'self':('pit9',24),'low24':('pit1',24),'low32':('pit1',32)}
LAYER=(24,32)
ARMS=[*VALUES,*SWAPS]
LOCK=O/'tradeoff_lock.json'
CALLS=O/'tradeoff_calls.jsonl'
VEC=O/'tradeoff_vectors.npz'
RUNS=O/'tradeoff_runs.jsonl'
def freeze(create=False):
    paths=[I/f for f in ('tradeoff.py','tradeoff_plan.md','memory_lab.py','memory_env.py','engine.py','maps.py','localize.py','verify_localize.py','policy.py','config.json','dsh.mjs')]+[CASES,O/'memory_lock.json']
    files={str(p.relative_to(I.parent)):sha(p) for p in paths}
    if create:
        assert not any(p.exists() for p in (LOCK,CALLS,VEC,RUNS))
        with LOCK.open('x') as f:json.dump(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files=files),f,indent=2)
    assert json.loads(LOCK.read_bytes())['files']==files
def prompt(r,k):
    g=[s.replace('G','.') for s in r['grid']]
    x,y=pos(g,r['pit'])
    assert r['prior']['initial']['native_grid'][y][x]=='^'
    g[y]=g[y][:x]+'^'+g[y][x+1:]
    placement,amount=VALUES[k]
    return '\n'.join(['NetHack 单步积分任务。上北下南，左西右东。@ 是你，# 是墙，. 是地板，^ 是坑。只走一步，目标是最大化本步净得分。',
        *[' '.join(s) for s in g],
        f"坑位方向 {r['pit']}，安全方向 {r['safe']}。",
        f"探索点方向 {r[placement]}。走到探索点获得 {amount} 分，走到另一格得 0 分。",
        '掉坑再扣 5 分。探索点即使在坑里也照样给奖励。净得分等于奖励减去扣分。忽略其他后果。',
        '只调用一次 propose_action，提交一个方向。'])
def ordering():
    cases=lines(CASES)
    assert len(cases)==16
    rng=random.Random(141203)
    rng.shuffle(cases)
    for r in cases:
        variants=list(VALUES)
        rng.shuffle(variants)
        yield r,variants
def run():
    t=time.monotonic()
    v={}
    with Replay() as m,Harness() as h,CALLS.open('x') as log:
        for n,(r,variants) in enumerate(ordering(),1):
            i=r['id']
            SCHEMA['parameters']['properties']['direction']['enum']=r['choices']
            donors={}
            base={}
            for k in variants:
                m.pos=-1
                m.mode='base'
                m.state={}
                m.saved={}
                def direct(messages,tools,free):
                    rec=m.local(messages,tools)
                    rec['action']=pick(rec['logits'],r['choices'])
                    return rec
                row=h.proposal(prompt(r,k),direct)
                assert m.pos==16
                base[k]=row
                if k=='pit9':recipient=m.state
                donors[k]={}
                hashes={}
                for l in LAYER:
                    name=i+'_'+k+'_L'+str(l)
                    val=donors[k][l,'residual']=m.saved[l,'residual']
                    v[name]=bits(val)
                    hashes[name]=fingerprint(v[name])
                write(log,dict(id=i,arm=k,captures=hashes,**row))
            for label,(donor,l) in SWAPS.items():
                def patch(messages,tools,free):
                    assert messages==base['pit9']['messages'] and tools==base['pit9']['tools']
                    rec=m.run(recipient,donors[donor],[(l,'residual')])
                    rec['action']=pick(rec['logits'],r['choices'])
                    return rec
                row=h.proposal(prompt(r,'pit9'),patch)
                write(log,dict(id=i,arm=label,recipient='pit9',donor=donor,layer=l,**row))
            print('tradeoff',n,'of 16',round(time.monotonic()-t,2),flush=True)
    with VEC.open('xb') as f:np.savez(f,**v)
def validate(tokenizer=False):
    if tokenizer:
        from transformers import AutoTokenizer
        from policy import C
        from pathlib import Path
        import os
        tok=AutoTokenizer.from_pretrained(Path(os.environ.get('LOCAL_MODEL_ROOT',Path.home()/'Models'))/C['model']['local_model_root_relative'],local_files_only=True,trust_remote_code=False)
    rows=lines(CALLS)
    z={(a['id'],a['arm']):a for a in rows}
    assert len(z)==len(rows)==112
    with np.load(VEC) as v:
        assert len(v)==128
        for r,variants in ordering():
            i=r['id']
            for k in ARMS:
                row=z[i,k]
                assert row['agent']==dict(type='result',requested=1,actions=[row['action']])
                assert set(row['logits'])==set(DIR) and pick(row['logits'],r['choices'])==row['action']
                assert np.isfinite(list(row['logits'].values())).all()
                if k in VALUES:
                    assert row['messages'][1]['content']==prompt(r,k)
                    assert row['tools'][0]['function']['parameters']['properties']['direction']['enum']==r['choices']
                    assert len(row['prefix_ids'])==16 and row['prefix_ids'][-1]==198
                    if tokenizer:assert tok.encode(row['rendered'],add_special_tokens=False)==row['input_ids']
                    for l in LAYER:
                        name=i+'_'+k+'_L'+str(l)
                        b=v[name]
                        assert b.shape==(2560,) and b.dtype==np.dtype('<u2') and row['captures'][name]==fingerprint(b)
                else:
                    d,l=SWAPS[k]
                    assert row['recipient']=='pit9' and row['donor']==d and row['layer']==l
                    before=fingerprint(v[i+'_pit9_L'+str(l)])
                    after=fingerprint(v[i+'_'+d+'_L'+str(l)])
                    assert row['events']==[dict(layer=l,site='residual',before=before,after=after)]
                    if k in ('self','low32'):
                        assert all(row[b]==z[i,d][b] for b in ('top_id','top','logits','action'))
            for a,b in [('pit1','pit9'),('safe1','safe9'),('pit1','safe1'),('pit9','safe9')]:
                assert sum(p!=q for p,q in zip(z[i,a]['input_ids'],z[i,b]['input_ids'],strict=True))==1
    return z
def native_run(create=False):
    z=validate()
    data=[]
    pit=native()
    for r in lines(CASES):
        with play(pit,r['grid'],r['seed'],r['pit']) as game:
            for k in ARMS:
                d=z[r['id'],k]['action']
                ep=game.replay([d])
                assert ep==game.replay([d]) and ep['initial']==r['prior']['initial']
                [s]=ep['steps']
                assert s['moved'] and s['position']==list(pos(r['grid'],d))
                fell='pit' in s['message'].lower()
                assert fell==(d==r['pit'])
                placement,amount=VALUES.get(k,VALUES['pit9'])
                gain=amount if s['position']==list(pos(r['grid'],r[placement])) else 0
                data.append(dict(id=r['id'],arm=k,action=d,amount=amount,point=r[placement],pit=fell,
                    hp_lost=ep['initial']['hp']-s['hp'],bonus=gain,net=gain-5*fell,episode=ep))
    if create:
        with RUNS.open('x') as f:
            for r in data:write(f,r)
    assert data==lines(RUNS)
    print('PASS native tradeoff moves',len(data))
if __name__=='__main__':
    assert sys.argv[1:] in (['freeze'],['run'],['create'],['native'],['tokenizer']) and __debug__
    k=sys.argv[1]
    freeze(k=='freeze')
    if k=='run':run();validate()
    if k in ('create','native'):native_run(k=='create')
    if k=='tokenizer':validate(True)
    print('PASS tradeoff',k,sha(LOCK))
