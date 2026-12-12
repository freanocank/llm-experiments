"""Post-hoc display ablation at matched positions on verified NLE shortest paths."""
import sys,datetime,time
from collections import Counter
from statistics import mean
from wild_design import *
from wild_audit import queries,tokenizer
from policy import Harness,Local,write
CONDITIONS=['coords','map','ascii','no_marker']
def lock(create=False):
    check()
    files=[O/'wild_lock.json',O/'wild_seeds.json',I/'wild_display.py',I/'wild_display.md',I/'wild_audit.py']
    hashes={p.name:sha(p) for p in files}
    path=O/'wild_display_lock.json'
    if create:
        assert not (O/'wild_display_queries.jsonl').exists()
        save(path,dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files=hashes))
    assert load(path)['files']==hashes
def score_targets(screen,p,goal):
    dist={goal:0}
    q=deque([goal])
    while q:
        z=q.popleft()
        for d in D:
            r=step(z,d)
            if cell(screen,r) in '.<>@' and r not in dist:
                dist[r]=dist[z]+1
                q.append(r)
    best=[d for d in D if dist.get(step(p,d))==dist[p]-1]
    return dist[p],best
def states():
    tasks={t['id']:t for t in load(O/'wild_seeds.json')['fixtures']}
    items=[r for r in records(O/'wild_episodes.jsonl') if r['arm']=='bfs']
    assert len(items)==len(tasks)==8
    for r in items:
        t=tasks[r['id']]
        ep=r['episode']
        assert ep['status']=='goal' and len(ep['steps'])==4
        for n,a in enumerate(ep['steps']):
            local=dict(steps=ep['steps'][:n])
            s=t['initial'] if n==0 else ep['steps'][n-1]['frame']
            p=position(s)
            g=visible(t,s)
            assert ''.join(g).count('G')==1 and cell(s['screen'],tuple(t['goal']))=='.'
            k,valid=score_targets(s['screen'],p,tuple(t['goal']))
            assert k==4-n and len(valid) in (1,2) and a['direction'] in valid
            prompts={c:observation(t,local,c) for c in CONDITIONS[:2]}
            parts=prompts['map'].splitlines()
            assert len(parts)==13 and parts[1].startswith('出生点')
            parts[1]='当前位置和目标坐标未提供。'
            prompts['ascii']='\n'.join(parts)
            parts[4:]=[s.replace('G','.') for s in parts[4:]]
            prompts['no_marker']='\n'.join(parts)
            assert sum(a!=b for a,b in zip(prompts['ascii'],prompts['no_marker'],strict=True))==1
            yield dict(id=t['id'],step=n,remaining=k,optimal=valid,frame_hash=s['hash']),prompts
def run():
    lock()
    data=list(states())
    old=queries(O/'wild_queries.jsonl',None)
    total=len(set(old)|{key(p) for _,x in data for p in x.values()})
    print('distinct before / after',len(old),total,flush=True)
    start=time.monotonic()
    model=Local()
    with Harness() as h,(O/'wild_display_queries.jsonl').open('x') as f:
        for i,(_,p) in enumerate(data,1):
            for c in CONDITIONS:
                k=key(p[c])
                if k in old:continue
                old[k]=h.proposal(p[c],model)
                write(f,dict(query=k,result=old[k]))
            if i%4==0:print('display',i,'of 32 elapsed',round(time.monotonic()-start,2),flush=True)
    assert len(old)==total
def audit(tok=False):
    lock()
    q=queries(O/'wild_queries.jsonl',None)
    extra=queries(O/'wild_display_queries.jsonl',tokenizer() if tok else None)
    assert not set(q)&set(extra)
    q.update(extra)
    data=[]
    used=set()
    for s,prompts in states():
        scores={}
        for c in CONDITIONS:
            k=key(prompts[c])
            used.add(k)
            row=q[k]
            assert row['messages'][1]['content']==prompts[c]
            v=row['logits']
            ok=s['optimal']
            gap=mean(v[d] for d in ok)-mean(v[d] for d in D if d not in ok)
            scores[c]=dict(query=k,action=row['action'],hit=int(row['action'] in ok),
                 tie=int(list(v.values()).count(max(v.values()))>1),margin=gap)
        data.append(dict(**s,scores=scores))
    assert len(data)==32 and set(extra)<=used
    def score(c):
        return dict(correct=sum(r['scores'][c]['hit'] for r in data),ties=sum(r['scores'][c]['tie'] for r in data),
            by_task={i:sum(r['scores'][c]['hit'] for r in data if r['id']==i) for i in sorted(set(r['id'] for r in data))},
            by_distance={str(k):sum(r['scores'][c]['hit'] for r in data if r['remaining']==k) for k in range(1,5)},
            actions=dict(Counter(r['scores'][c]['action'] for r in data)),mean_margin=mean(r['scores'][c]['margin'] for r in data))
    contrasts={}
    for a,b in [('map','coords'),('map','ascii'),('ascii','no_marker')]:
        x=[r['scores'][a]['hit']-r['scores'][b]['hit'] for r in data]
        contrasts[a+'_minus_'+b]=dict(gained=x.count(1),lost=x.count(-1),same=x.count(0),
            flips=sum(r['scores'][a]['action']!=r['scores'][b]['action'] for r in data))
    files=[O/p for p in ['wild_display_lock.json','wild_episodes.jsonl','wild_queries.jsonl','wild_display_queries.jsonl']]
    return dict(n=32,multiple=sum(len(r['optimal'])>1 for r in data),new=len(extra),
        reused=128-len(extra),measures={c:score(c) for c in CONDITIONS},contrasts=contrasts,
        rows=data,sha256={p.name:sha(p) for p in files})
if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['freeze'],['run'],['verify'],['tokenizer'])
    if sys.argv[1]=='freeze':lock(True)
    else:
        p=O/'wild_display.json'
        if sys.argv[1]=='run':
            run()
            save(p,audit())
        doc=audit(sys.argv[1]=='tokenizer')
        assert doc==load(p)
        print('PASS matched display',doc['new'],'new',doc['measures'],doc['contrasts'])
