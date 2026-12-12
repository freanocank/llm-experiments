"""Four declared comparisons and a transparent table of every family contrast."""
from collections import Counter,defaultdict
from itertools import permutations
from math import comb
from pathlib import Path
import numpy as np
import json,sys,csv,io
from policy import O,lines,DIR,choose
from maps import OP,question,make,path,go,D
from collect import digest
from lock import check
from gates import lock as gatecheck
def stats(q):
    assert len(q)==32
    a=np.array(q,dtype=float)
    rng=np.random.Generator(np.random.PCG64(121203))
    indices=np.hstack([rng.choice(np.arange(j,32,2),size=(20000,16)) for j in range(2)])
    pos,neg=int((a>0).sum()),int((a<0).sum())
    n=pos+neg
    p=min(1,2*sum(comb(n,i) for i in range(min(pos,neg)+1))/2**n)
    return dict(estimate=float(a.mean()),ci95=np.quantile(a[indices].mean(1),[.025,.975]).tolist(),
                horizontal_goal=float(a[1::2].mean()),vertical_goal=float(a[::2].mean()),
                positive=pos,negative=neg,zero=32-n,p=p)
def holm(results):
    floor=0.
    for rank,key in enumerate(sorted(results,key=lambda k:results[k]['p'])):
        floor=max(floor,min(1,results[key]['p']*(len(results)-rank)))
        results[key]['holm']=floor
def audit(tokenizer=False):
    for k in ['select','replica','repair','replay','long']:check(k)
    gatecheck()
    cases=list(make())
    assert cases==lines(O/'cases.jsonl')
    if tokenizer:
        from transformers import AutoTokenizer
        from policy import C
        import os
        model=Path(os.environ.get('LOCAL_MODEL_ROOT',Path.home()/'Models'))/C['model']['local_model_root_relative']
        tok=AutoTokenizer.from_pretrained(model,local_files_only=True,trust_remote_code=False)
    for stage in ('dev','test'):
        data=lines(O/(stage+'.jsonl'))
        gold={q['id']:q for q in cases if q['split']==stage}
        assert len(data)==len(gold) and {r['id'] for r in data}==set(gold)
        detour={r['id']:r for r in data if r['condition']=='detour'}
        with np.load(O/('dev_states.npz' if stage=='dev' else 'states.npz')) as vec,np.load(O/f'localize_{stage}_vectors.npz') as sites:
            assert len(vec)==len(data)
            for r in data:
                assert all(r[k]==v for k,v in gold[r['id']].items())
                assert r['agent']['actions']==[r['action']]==[choose(r['logits'])]
                assert len(r['input_ids'])==462 and r['messages'][1]['content']==question(r['grid'])
                if tokenizer:assert tok.encode(r['rendered'],add_special_tokens=False)==r['input_ids']
                assert len(r['prefix_ids'])==16 and r['prefix_ids'][-1]==198
                name=r['id']+'_L24'
                assert r['captures']=={name:digest(vec[name])}
                assert r['route']==path(r['grid']) and all(go(r['grid'],(4,4),d)!=(4,4) for d in D)
                if r['id'] in detour:
                    assert np.array_equal(sites[name+'_residual'],vec[name])
                    s=detour[r['family']+'_'+r['goal']+'_'+OP[r['optimal']]]
                    assert sum(x!=y for x,y in zip(r['input_ids'],s['input_ids']))==4
                    assert sum(x!=y for x,y in zip(''.join(r['grid']),''.join(s['grid'])))==4
        print('PASS maps, prompts, action ties, L24 digests, native and patch consistency',stage,len(data))
    if tokenizer:
        for f in ['templates','gates','long_decisions','route_probe','first_extra']:
            for r in lines(O/(f+'.jsonl')):
                if r.get('type')=='header':continue
                r=r.get('result',r)
                r=r.get('raw',r)
                assert tok.encode(r['rendered'],add_special_tokens=False)==r['input_ids']
        print('PASS supplementary tokenization')
def analyze():
    raw=sorted(lines(O/'test.jsonl'),key=lambda r:r['id'])
    det=[r for r in raw if r['condition']=='detour']
    direct=[r for r in raw if r['condition']=='direct']
    patch={(r['id'],r['kind']):r for r in lines(O/'localize_test.jsonl')}
    steers={r['id']:r for r in lines(O/'repair.jsonl')}
    def m(x,d):return x['logits'][d]-x['logits'][OP[d]]
    def signs(r):
        i=r['id']
        opt=r['optimal']
        assert patch[i,'base']['logits']==r['logits']
        return dict(H1=m(r,opt),H2=m(r,r['goal']),
            H3=m(patch[i,'joint_low'],opt)-m(patch[i,'joint'],opt),
            H4=int(steers[i]['action']==opt)-int(r['action']==opt))
    families=[]
    for j in range(32):
        fam='t%02d'%j
        rows=[signs(r) for r in det if r['family']==fam]
        assert len(rows)==4
        families.append(dict(family=fam,**{k:sum(r[k] for r in rows)/4 for k in rows[0]}))
    main={k:stats([r[k] for r in families]) for k in ['H1','H2','H3','H4']}
    holm(main)
    compare=json.loads((O/'localize_test_summary.json').read_bytes())['contrasts']['joint_minus_joint_low']
    assert main['H3']['estimate']==compare['mean'] and main['H3']['ci95']==compare['ci95']
    def summary(rows):
        def score(fn):
            pred={r['id']:fn(r,steers[r['id']]) for r in rows}
            hit={r['id']:pred[r['id']]==r['optimal'] for r in rows}
            z=dict(n=len(rows),correct=sum(hit.values()),toward_goal=sum(pred[r['id']]==r['goal'] for r in rows),
                changed=sum(pred[r['id']]!=r['action'] for r in rows),actions=dict(Counter(pred.values())),
                gained=sum(hit[r['id']] and r['action']!=r['optimal'] for r in rows),
                lost=sum(not hit[r['id']] and r['action']==r['optimal'] for r in rows))
            if len(rows)==128:
                pairs=defaultdict(list)
                for r in rows:pairs[r['family'],r['goal']].append(r['id'])
                assert len(pairs)==64
                z.update(both=sum(hit[i] and hit[j] for i,j in pairs.values()),flips=sum(pred[i]!=pred[j] for i,j in pairs.values()))
            return z
        return {k:score(fn) for k,fn in dict(raw=lambda r,s:r['action'],readout=lambda r,s:s['pred'],
            steer=lambda r,s:s['action'],opposite=lambda r,s:s['shifts'][OP[s['pred']]]['action'],
            oracle=lambda r,s:s['shifts'][r['optimal']]['action']).items()}
    def ties(rows):
        out=[]
        for perm in permutations(DIR):
            count=sum(max(perm,key=r['logits'].get)==r['optimal'] for r in rows)
            out.append(count)
        return [min(out),max(out)]
    def margin_decomp(rows):
        out=[]
        for r in rows:
            i=r['id']
            a=r['optimal']
            z=r['logits']
            new=patch[i,'joint']['logits']
            gap=z[r['action']]-z[a]
            out.append((gap,max(abs(new[d]-z[d]) for d in D),max(new.values())-new[a]))
        return dict(wrong=sum(r['action']!=r['optimal'] for r in rows),
                    correct_behind=float(np.median([b[0] for b,r in zip(out,rows) if r['action']!=r['optimal']])),
                    max_change_median=float(np.median([b[1] for b in out])),max_change_max=max(b[1] for b in out),
                    ties_for_best=sum(b[0]==0 and r['action']!=r['optimal'] for b,r in zip(out,rows)),
                    correct_strictly_top=sum(sum(s>v for v in r['logits'].values())==3 for r in rows for s in [r['logits'][r['optimal']]]),
                    unchanged=sum(r['action']==patch[r['id'],'joint']['action'] for r in rows))
    long=lines(O/'long.jsonl')
    details={}
    for a in sorted({r['arm'] for r in long}):
        q=[r for r in long if r['arm']==a]
        assert len(q)==8
        details[a]={k:sum(r[k] for r in q) for k in ('down','success','repeated','bumps')}
        details[a].update(steps=sum(len(r['actions']) for r in q),arrived=[r['task']['id'] for r in q if r['success']],
                keys=sum(len(s['keys']) for r in q for s in r['episode']['steps']))
    return dict(main=main,families=families,detour=summary(det),direct=summary(direct),ties=ties(det),
            margins=margin_decomp(det),long=details,template_alignment=sum(z['action']==d for r in steers.values() for d,z in r['shifts'].items()),
            applied_matches_readout=sum(r['pred']==r['action'] for r in steers.values()))
def report(obj,create):
    dest=O/'statistics.json'
    q=io.StringIO()
    w=csv.DictWriter(q,fieldnames=list(obj['families'][0]),lineterminator='\n')
    w.writeheader()
    w.writerows(obj['families'])
    if create:
        with dest.open('x') as f:json.dump(obj,f,indent=2)
        with (O/'per_family.csv').open('x') as f:f.write(q.getvalue())
    assert obj==json.loads(dest.read_bytes()) and q.getvalue()==(O/'per_family.csv').read_text()
    print('PASS four tests, sign counts, crossed labels, interventions, trajectories')
    for k,v in obj['main'].items():print(k,v)
if __name__=='__main__':
    assert sys.argv[1:] in (['create'],['verify'],['tokenizer'])
    audit(sys.argv[1]=='tokenizer')
    if sys.argv[1]!='tokenizer':report(analyze(),sys.argv[1]=='create')
