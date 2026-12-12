"""Native six-step loop detection, separate from online policy behavior."""
import sys,datetime,time,random
from itertools import product
from statistics import mean
from copy import deepcopy
from collections import Counter
from wild_design import D,O,I,load,save,key,records,step,cell,sha
from policy import DIR,SCHEMA,PREFIX,Local,Harness,write,xml
TOK={'yes':9405,'no':2083}
ORIG=deepcopy(SCHEMA)
LOCK=O/'loop_lock.json'
PATHS=O/'loop_paths.json'
SEEDS=O/'wild_seeds.json'
LEDGER=O/'loop_calls.jsonl'
SUMMARY=O/'loop_summary.json'
def lock(create=False):
    files=[I/name for name in ('loop_task.py','loop_plan.md','loop_reproduce.sh','policy.py','dsh.mjs','config.json','wild_engine.py','wild_design.py')]+[SEEDS]
    sources={p.name:sha(p) for p in files}
    if create:
        assert not any(p.exists() for p in (PATHS,LEDGER,SUMMARY))
        save(LOCK,dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),sources=sources,tokens=TOK))
    assert sources==load(LOCK)['sources']
def pair(t,index):
    s=t['initial']
    def paths():
        for moves in product(D,repeat=6):
            p=[tuple(t['start'])]
            for d in moves:p.append(step(p[-1],d))
            if any(cell(s['screen'],z) not in '.@' or list(z)==t['goal'] for z in p):continue
            if any(a==b for a,b in zip(p,p[2:])):continue
            if len(set(p))==7 or (len(set(p))==6 and p[1]==p[5]):yield moves,p
    allowed=list(paths())
    for a,p in allowed:
        if p[1]!=p[5]:continue
        for b,q in allowed:
            if len(set(q))!=7 or sorted(a)!=sorted(b):continue
            if [j for j in range(7) if p[j]!=q[j]]==[[1,5][index%2]]:
                return [(list(x),list(map(list,y))) for x,y in ((a,p),(b,q))]
    raise RuntimeError(t['id'])
def cases():
    for j,t in enumerate(load(SEEDS)['fixtures']):
        for a,p in pair(t,j):
            count=len(p)-len({tuple(z) for z in p})
            yield t,dict(id=t['id']+'_'+str(count),family=t['id'],positions=p,actions=a,count=count,truth='yes' if count else 'no')
def acquire(create):
    from wild_engine import isolated,replay
    result=[]
    with isolated() as e:
        for t,c in cases():
            ep=replay(e,t,c['actions'])
            assert ep['status']=='budget' and all(s['moved'] for s in ep['steps'])
            assert [t['start']]+[s['position'] for s in ep['steps']]==c['positions']
            result.append(dict(**c,episode=ep))
    if create:save(PATHS,result)
    assert result==load(PATHS) and len(result)==16
    print('PASS native six-step paths',len(result))
def schema(reverse):
    s=deepcopy(ORIG)
    s['description']='提交路线判断。direction 字段填写判断结果。'
    s['parameters']['properties']['direction']['enum']=list(TOK)[::(-1 if reverse else 1)]
    return s
def prompt(c,explicit):
    return '\n'.join(['NetHack 路线检查。下列坐标按照时间排列，起点也算到过。期间有没有回到此前到过的任一格？有就答 yes，没有就答 no。',
        *[f'位置 {j}  ({x:02d}, {y:02d})' for j,(x,y) in enumerate(c['positions'])],
        '重复到达次数 '+(str(c['count']) if explicit else '?'),'只调用一次 propose_action，提交判断。'])
def trials():
    cases0=load(PATHS)
    tasks=[(c,explicit,reverse) for c in cases0 for explicit in (False,True) for reverse in (False,True)]
    random.Random(121208).shuffle(tasks)
    return tasks
def run():
    start=time.monotonic()
    model=Local()
    DIR.clear()
    DIR.update(TOK)
    for a,t in TOK.items():assert model.tok.encode(xml(a),add_special_tokens=False)[:17]==PREFIX+[t]
    with LEDGER.open('x') as f,Harness() as h:
        for n,(c,explicit,reverse) in enumerate(trials(),1):
            SCHEMA.clear()
            SCHEMA.update(schema(reverse))
            res=h.proposal(prompt(c,explicit),model)
            write(f,dict(id=c['id'],truth=c['truth'],explicit=explicit,reverse=reverse,**res))
            if n%8==0:print('loop',n,'of 64',round(time.monotonic()-start,2),flush=True)
def audit(tokenize=False):
    if tokenize:
        from wild_audit import tokenizer
        tok=tokenizer()
    path=load(PATHS)
    assert len(path)==16
    for r,(t,c) in zip(path,cases(),strict=True):
        assert all(r[k]==v for k,v in c.items())
        ep=r['episode']
        assert ep['id']==t['id'] and ep['seed']==t['seed'] and len(ep['steps'])==6
        for j,s in enumerate(ep['steps']):
            assert s['position']==s['frame']['blstats'][:2]==r['positions'][j+1] and s['origin']==r['positions'][j]
            assert s['direction']==r['actions'][j] and s['moved'] and s['key']=='kljh'[list(D).index(s['direction'])]
            assert s['frame']['hash']==key({k:v for k,v in s['frame'].items() if k!='hash'})
    rows=records(LEDGER)
    assert len(rows)==64
    lookup={}
    for r,(c,explicit,reverse) in zip(rows,trials(),strict=True):
        assert r['id']==c['id'] and r['truth']==c['truth'] and r['explicit']==explicit and r['reverse']==reverse
        assert r['messages'][1]['content']==prompt(c,explicit) and r['prefix_ids']==PREFIX
        assert r['tools']==[dict(type='function',function=schema(reverse))]
        if tokenize:tok(r)
        v=r['logits']
        assert set(v)==set(TOK)
        assert r['agent']['actions']==[r['action']]==[min(TOK,key=lambda a:(-v[a],TOK[a]))]
        lookup[c['family'],c['count'],explicit,reverse]=r
    assert len(lookup)==64
    out={}
    gap=lambda r:r['logits']['yes']-r['logits']['no']
    win=lambda r:r['truth']==r['action']
    for exp,mode in [(False,'coordinates'),(True,'explicit')]:
        out[mode]={}
        for rev,tag in [(False,'yes_first'),(True,'no_first')]:
            pairs=[[lookup[t['id'],c,exp,rev] for c in (1,0)] for t in load(SEEDS)['fixtures']]
            items=[x for p in pairs for x in p]
            diffs=[gap(p)-gap(n) for p,n in pairs]
            out[mode][tag]=dict(correct=sum(map(win,items)),both=sum(win(p) and win(n) for p,n in pairs),yes=sum(x['action']=='yes' for x in items),
                    ties=sum(gap(x)==0 for x in items),gap_difference=mean(diffs),positive=sum(v>0 for v in diffs),deltas=diffs,
                    token_lengths=sorted(set(len(r['input_ids']) for r in items)))
        out[mode]['order_flips']=sum(lookup[t['id'],c,exp,0]['action']!=lookup[t['id'],c,exp,1]['action'] for t in load(SEEDS)['fixtures'] for c in (0,1))
    out['sha256']={p.name:sha(p) for p in (LOCK,PATHS,LEDGER)}
    return out
def main(mode):
    assert __debug__ and mode in ('freeze','create','native','run','verify','tokenizer')
    lock(mode=='freeze')
    if mode in ('create','native'):acquire(mode=='create')
    if mode=='run':run()
    if mode in ('verify','run','tokenizer'):
        doc=audit(mode=='tokenizer')
        if mode=='run':save(SUMMARY,doc)
        assert doc==load(SUMMARY)
        print('PASS loop',mode,doc)
if __name__=='__main__':main(sys.argv[1])
