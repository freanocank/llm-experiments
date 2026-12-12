"""Recompute all natural-room observations, tool actions and outcome measures from local ledgers."""
import os,sys,json
from collections import Counter
from statistics import mean
from wild_design import *
from policy import PREFIX,SCHEMA,C
def tokenizer():
    from transformers import AutoTokenizer
    path=Path(os.environ.get('LOCAL_MODEL_ROOT',Path.home()/'Models'))/C['model']['local_model_root_relative']
    tok=AutoTokenizer.from_pretrained(path,local_files_only=True,trust_remote_code=False)
    tpl=(path/'chat_template.jinja').read_text()
    def verify(r):
        assert tok.encode(r['rendered'],add_special_tokens=False)==r['input_ids']
        prompt=tok.apply_chat_template(r['messages'],tools=r['tools'],tokenize=False,chat_template=tpl,
                       add_generation_prompt=True,enable_thinking=False)
        assert r['rendered']==prompt
    return verify
def queries(path,tok):
    out={}
    for obj in records(path):
        k=obj['query']
        z=obj['result']
        assert k not in out and k==key(z['messages'][1]['content'])
        assert z['tools']==[dict(type='function',function=SCHEMA)] and z['prefix_ids']==PREFIX
        assert z['action']==choose(z['logits']) and set(z['logits'])==set(DIR)
        assert z['agent']==dict(type='result',requested=1,actions=[z['action']])
        if tok:tok(z)
        out[k]=z
    return out
def check_state(frame):
    assert frame['hash']==key({k:v for k,v in frame.items() if k!='hash'})
    assert len(frame['screen'])==21 and all(len(row)==79 for row in frame['screen'])
    if not frame['terminal'] and frame['normal']:
        assert cell(frame['screen'],position(frame))=='@'
def inspect(t,r):
    ep=r['episode']
    assert r['id']==t['id']==ep['id'] and ep['seed']==t['seed']
    assert 0<len(r['actions'])==len(ep['steps'])<=6
    p=tuple(t['start'])
    seen={p}
    collisions=0
    dist=0
    fixed=0
    for j,(d,z) in enumerate(zip(r['actions'],ep['steps'],strict=True)):
        s=z['frame']
        check_state(s)
        assert z['direction']==d and z['key']=='kljh'[list(D).index(d)] and tuple(z['origin'])==p
        new=position(s)
        assert new==tuple(z['position']) and new in (p,step(p,d)) and z['moved']==(p!=new)
        if p==new:collisions+=1
        else:
            g=t['goal']
            dist+=int(sum(abs(a-b) for a,b in zip(p,g))>sum(abs(a-b) for a,b in zip(new,g)))
        p=new
        seen.add(new)
        status='terminal' if s['terminal'] else 'prompt' if any(s['misc']) or not s['normal'] else 'depth' if s['blstats'][12]!=1 else 'goal' if list(p)==t['goal'] else 'budget' if j==5 else 'active'
        if j<len(r['actions'])-1:assert status=='active'
    assert status==ep['status']
    return dict(id=r['id'],success=int(status=='goal'),status=status,attempts=len(r['actions']),
        no_move=collisions,repeat=len(r['actions'])+1-len(seen),distance_decreased=dist,
        full_turns=s['blstats'][20]-t['initial']['blstats'][20])
def analyze(tokenize=False):
    check()
    src=load(O/'wild_seeds.json')
    tasks={t['id']:t for t in src['fixtures']}
    reject=src['rejections']
    assert len(tasks)==8 and {t['seed'] for t in tasks.values()}|{r['seed'] for r in reject}==set(range(SEED,SEED+len(reject)+8))
    for (offset,bump),t in zip(TASKS,tasks.values(),strict=True):
        s=t['initial']
        check_state(s)
        assert position(s)==tuple(t['start']) and tuple(a-b for a,b in zip(t['goal'],t['start']))==offset
        assert bump==t['bump'] and walk(s['screen'],position(s),bump) in '|-'
        assert len(shortest(s,t['goal']))==4
    q=queries(O/'wild_queries.jsonl',tokenizer() if tokenize else None)
    used=[]
    def get(prompt):
        k=key(prompt)
        used.append(k)
        r=q[k]
        assert r['messages'][1]['content']==prompt
        return r
    rows=records(O/'wild_episodes.jsonl')
    episodes={a:[] for a in ARMS}
    for (i,a),r in zip([(i,a) for i in tasks for a in ARMS],rows,strict=True):
        t=tasks[i]
        assert (r['id'],r['arm'])==(i,a)
        score=inspect(t,r)
        assert score['status']!='active'
        changes=0
        for j,(d,k) in enumerate(zip(r['actions'],r['queries'],strict=True)):
            ep=dict(steps=r['episode']['steps'][:j])
            assert decision(t,ep,a,get)==(d,k)
            if k is not None:
                changes+=d!=q[k]['action']
                if a!='ranked':assert k==key(observation(t,ep,a))
        if a=='bfs':assert score['success'] and score['attempts']==4
        score.update(overrides=changes)
        episodes[a].append(score)
    groups={}
    for a,s in episodes.items():
        groups[a]={k:sum(r[k] for r in s) for k in ('success','attempts','no_move','repeat','distance_decreased','full_turns','overrides')}
        groups[a]['statuses']=dict(Counter(r['status'] for r in s))
    ref=records(O/'wild_bumps.jsonl')
    matched={a:[] for a in ARMS[:4]}
    for t,r in zip(tasks.values(),ref,strict=True):
        score=inspect(t,r)
        assert score['no_move']==2 and r['actions']==[t['bump']]*2
        assert visible(t,r['episode']['steps'][-1]['frame'])==visible(t,t['initial'])
        assert set(r['proposals'])==set(matched)
        for a in matched:
            d,k=decision(t,r['episode'],a,get)
            assert [d,k]==r['proposals'][a]
            if a in ['map','coords']:assert k==key(observation(t,dict(steps=[]),a))
            z=q[k]['logits']
            gap=z[t['bump']]-mean(v for d0,v in z.items() if d0!=t['bump'])
            matched[a].append(dict(id=t['id'],direction=d,retry=int(d==t['bump']),retry_gap=gap))
    assert set(used)==set(q)
    contrasts={}
    for key1,key0 in [('map','coords'),('both','history'),('history','coords'),('both','map')]:
        def diff(source,f):
            return [x[f]-y[f] for x,y in zip(source[key1],source[key0],strict=True)]
        scores=diff(episodes,'success')
        gaps=diff(matched,'retry_gap')
        contrasts[key1+'_minus_'+key0]=dict(wins=scores.count(1),losses=scores.count(-1),ties=scores.count(0),
               matched_retry_gap_change=mean(gaps),matched_retry_gap_by_seed=gaps)
    matched_summary={a:dict(retries=sum(r['retry'] for r in s),mean_retry_gap=mean(r['retry_gap'] for r in s)) for a,s in matched.items()}
    hashes={p.name:sha(p) for p in [O/'wild_lock.json',O/'wild_seeds.json',O/'wild_queries.jsonl',O/'wild_episodes.jsonl',O/'wild_bumps.jsonl']}
    return dict(n=8,accepted=[t['seed'] for t in tasks.values()],rejected=dict(Counter(r['reason'] for r in reject)),
        groups=groups,matched_summary=matched_summary,contrasts=contrasts,episodes=episodes,matched=matched,
        unique_queries=len(q),requested=len(used),reused=len(used)-len(q),sha256=hashes)
def main():
    assert __debug__ and sys.argv[1:] in (['create'],['verify'],['tokenizer'])
    doc=analyze(sys.argv[1]=='tokenizer')
    path=O/'wild_summary.json'
    if sys.argv[1]=='create':save(path,doc)
    assert load(path)==doc
    print('PASS wild',sys.argv[1],doc['unique_queries'],'distinct',doc['requested'],'total requests')
    for a,z in doc['groups'].items():print(a,z)
    print('Matched',doc['matched_summary'])
if __name__=='__main__':main()
