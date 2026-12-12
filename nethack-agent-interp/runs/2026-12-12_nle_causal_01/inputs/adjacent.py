"""Exploratory paired target relocation. New seeds, no directional word, no patch."""
from pathlib import Path
from datetime import datetime,timezone
import json,sys,random,hashlib,statistics
from collections import Counter
from policy import O,I,lines,write,question,choose,DIR,sha
from lock import check
R=I.parent
PLAN=R/'adjacent-lock.json'
ALT=O/'adjacent.jsonl'
PAIR=O/'adjacent_maps.jsonl'
SKIP=O/'adjacent_rejections.jsonl'
RESULT=O/'adjacent_summary.json'
def lock():
    check()
    hashes={str(p.relative_to(R)):sha(p) for p in [I/'adjacent.py',I/'policy.py',I/'nle_lab.py',R/'freeze.json',O/'policy.jsonl']}
    if sys.argv[1]=='freeze':
        assert not any(p.exists() for p in [ALT,PAIR,SKIP,RESULT])
        with PLAN.open('x') as f:
            json.dump(dict(time_utc=datetime.now(timezone.utc).isoformat(),hashes=hashes,
                 reason='Exploratory follow-up after seeing 53/64 south choices without a directional hint. Separate from H1-H3.',
                 design='64 additional starts from core 910010 upward. Alternate N/S and E/W pairs. Two reachable visible adjacent floors. Only G changes between prompts. Report double-correct, same action, mean paired signed margin shift toward first vs second, by axis. No significance tests.'),f,indent=2)
    assert json.loads(PLAN.read_text())['hashes']==hashes

def generate():
    import nle_lab as lab
    assert lab.nle.__version__=='1.3.0'
    old=lines(O/'fixtures.jsonl')
    maps={x['map_sha256'] for x in old}
    crops={x['grid_sha256'] for x in old}
    pairs=[]
    rejected=[]
    with lab.isolated() as env:
        for seed in range(910010,920010):
            dirs=['north','south'] if len(pairs)%2==0 else ['east','west']
            snap=lab.snapshot(env,lab.start_game(env,seed))
            here=snap['blstats'][:2]
            chars=snap['chars']
            key=lab.digest(chars)
            def skip(reason):
                rejected.append(dict(seed=seed,dirs=dirs,reason=reason))
            if lab.prompt(snap) or snap['blstats'][10]<=0 or lab.at(chars,here)!='@':
                skip('not_ready');continue
            if key in maps:
                skip('duplicate_map');continue
            targets=[lab.move(here,d) for d in dirs]
            if not all(lab.at(chars,t)=='.' for t in targets):
                skip('not_both_floor');continue
            grids=[lab.view(chars,here,t,here) for t in targets]
            if any(''.join(g).count('G')!=1 or ''.join(g).count('@')!=1 for g in grids):
                skip('ambiguous_markers');continue
            if any(lab.digest(g) in crops for g in grids):
                skip('duplicate_crop');continue
            assert [''.join(g).replace('G','.') for g in grids].count(''.join(grids[0]).replace('G','.'))==2
            row=dict(id='a%02d'%len(pairs),seed=seed,start=here,dirs=dirs,grids=grids,hash=lab.digest(snap),initial=snap)
            actual=[lab.replay(env,dict(row,target=t),[d]) for t,d in zip(targets,dirs)]
            if any(y['reason']!='goal' for y in actual):
                skip('not_both_reachable');continue
            maps.add(key)
            crops.update(lab.digest(g) for g in grids)
            pairs.append(dict(row,step_hashes=[y['hash'] for y in actual]))
            if len(pairs)==64:break
    assert len(pairs)==64
    for out,rows in [(PAIR,pairs),(SKIP,rejected)]:
        if sys.argv[1]=='generate':
            with out.open('x') as f:
                for row in rows:write(f,row)
        else:assert lines(out)==rows
    print('NLE',len(pairs),'paired adjacent targets, rejected',len(rejected))

def run():
    from policy import Local,Harness
    a=Local()
    trials=[(x,j) for x in lines(PAIR) for j in [0,1]]
    random.Random(910010).shuffle(trials)
    with ALT.open('x') as f,Harness() as agent:
        for n,(x,j) in enumerate(trials,1):
            ans=agent.proposal(question(x['grids'][j]),a)
            write(f,dict(id=x['id'],seed=x['seed'],goal=x['dirs'][j],side=j,**ans))
            if n%16==0:print('adjacent',n,'/ 128',flush=True)

def stats():
    pairs=lines(PAIR)
    rows=lines(ALT)
    data={(r['id'],r['side']):r for r in rows}
    assert len(data)==len(rows)==128
    result={}
    for label in ['all','north','east']:
        obs=[]
        for x in pairs:
            d,e=x['dirs']
            if label not in ['all',d]:continue
            a,b=[data[x['id'],j] for j in [0,1]]
            for j,t in enumerate([a,b]):
                assert t['seed']==x['seed'] and t['goal']==x['dirs'][j] and t['action']==choose(t['logits'])
                assert t['messages'][-1]['content']==question(x['grids'][j])
                assert t['agent']==dict(type='result',requested=1,actions=[t['action']])
            assert sum(i!=j for i,j in zip(a['rendered'],b['rendered'],strict=True))==2
            assert a['rendered'].replace('G','.')==b['rendered'].replace('G','.')
            gap=lambda r:r['logits'][d]-r['logits'][e]
            obs.append((a['action']==b['action'],a['action']==d,b['action']==e,gap(a)-gap(b)))
        result[label]=dict(pairs=len(obs),same=sum(t[0] for t in obs),both=sum(t[1] and t[2] for t in obs),
            hits=sum(t[1]+t[2] for t in obs),positive_shift=sum(t[3]>0 for t in obs),
            mean_shift=statistics.mean(t[3] for t in obs))
    result['actions']=Counter(r['action'] for r in rows)
    result['ties']=sum(list(r['logits'].values()).count(max(r['logits'].values()))>1 for r in rows)
    print(json.dumps(result))
    if sys.argv[1]=='run':
        with RESULT.open('x') as f:json.dump(result,f,indent=2)
    else:assert json.loads(RESULT.read_text())==result
if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    mode=sys.argv[1]
    assert mode in ('freeze','generate','recheck','run','verify')
    lock()
    if mode in ('generate','recheck'):generate()
    if mode=='run':run()
    if mode in ('run','verify'):stats()
