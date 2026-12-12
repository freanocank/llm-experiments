"""Paired natural-room tasks, policies and append-only local phase lock."""
import json,hashlib,datetime,sys
from pathlib import Path
from collections import deque
from policy import I,O,DIR,choose,sha
D={'north':(0,-1),'east':(1,0),'south':(0,1),'west':(-1,0)}
SEED=12141000
TASKS=[(d,n) for n in [2,3,4] for d in D]*4
OPPOSITE=dict(north='south',south='north',east='west',west='east')
def save(p,doc):
    with p.open('x') as f:json.dump(doc,f,indent=2,ensure_ascii=False,allow_nan=False)
def load(p):return json.loads(p.read_bytes())
def records(p):return [json.loads(line) for line in p.read_text().splitlines()]
def key(d):return hashlib.sha256(json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()
PREV=I.parents[1]/'2026-12-12_nle_transfer_04/outputs/wild_seeds.json'
P5=I.parents[1]/'2026-12-12_nle_recovery_05/outputs/wild_seeds.json'
P6=I.parents[1]/'2026-12-12_nle_budget_06/outputs/wild_seeds.json'
P7=I.parents[1]/'2026-12-12_nle_context_07/outputs/wild_seeds.json'
P8=I.parents[1]/'2026-12-12_nle_decisions_08'
P9=I.parents[1]/'2026-12-12_nle_confirm_09/outputs/contrast_seeds.json'
P10=I.parents[1]/'2026-12-12_nle_causal_10/outputs/contrast_seeds.json'
CLOCKWISE=dict(north='east',east='south',south='west',west='north')
UPSTREAM=(PREV,P5,P6,P7,*(P8/'outputs'/name for name in ('wild_seeds.json','contrast_seeds.json','follow_seeds.json')),P9,P10)
def bare(crop):return [s.replace('G','.') for s in crop]
def check(new=False):
    files=['wild_design.py','wild_engine.py','contrast_engine.py','maps_plan.md','policy.py','dsh.mjs','config.json']
    hashes={n:sha(I/n) for n in files}
    hashes['04_seeds']=sha(PREV)
    hashes['05_seeds']=sha(P5)
    hashes['06_seeds']=sha(P6)
    hashes['07_seeds']=sha(P7)
    for k in ('wild_seeds.json','contrast_seeds.json','follow_seeds.json'):hashes['08_'+k]=sha(P8/'outputs'/k)
    hashes['09_contrast_seeds.json']=sha(P9)
    hashes['10_contrast_seeds.json']=sha(P10)
    dest=O/'wild_lock.json'
    if new:
        assert not (O/'contrast_seeds.json').exists() and not (O/'wild_episodes.jsonl').exists()
        save(dest,dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),inputs=hashes))
    assert load(dest)['inputs']==hashes
def position(s):return tuple(s['blstats'][:2])
def step(p,d):return tuple(a+b for a,b in zip(p,D[d]))
def cell(g,p):
    x,y=p
    return g[y][x] if 0<=x<79 and 0<=y<21 else ' '
def walk(g,p,d):return cell(g,step(p,d))
def visible(t,s):
    p=position(s)
    def symbol(q):
        if q==p:return '@'
        if list(q)==t['goal']:return 'G'
        c=cell(s['screen'],q)
        return '?' if c==' ' else c
    return [''.join(symbol((x,y)) for x in range(p[0]-4,p[0]+5)) for y in range(p[1]-4,p[1]+5)]
def shortest(s,goal):
    p=position(s)
    q=deque([(p,[])])
    seen={p}
    while q:
        r,path=q.popleft()
        if r==tuple(goal):return path
        for d in D:
            n=step(r,d)
            if n not in seen and cell(s['screen'],n) in '.<>':
                seen.add(n)
                q.append((n,path+[d]))
    return []
def offset(t,p):return str((p[0]-t['start'][0],p[1]-t['start'][1]))
if __name__=='__main__':
    assert sys.argv[1:] in (['freeze'],['verify']) and __debug__
    check(sys.argv[1]=='freeze')
    print('PASS wild lock',sha(O/'wild_lock.json'))
