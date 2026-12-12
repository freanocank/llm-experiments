"""Post hoc replay joins. Mix first/second policy flags without generating new model outputs."""
import json,sys
from collections import Counter
import numpy as np
from study import correct,D,OPP
from stats import read,index,IDS,GOALS,interval,mean,tied,O

def summary():
    ex=index(read('executions'),('id','goal','arm'))
    tr=index(read('transfer'),('id','goal','kind'))
    n=index(read('neutral'))
    b=index(read('binding'),('id','goal','mark'))
    s=index(read('steps'),('id','goal','first'))
    ff={(r['id'],r['goal'],*r['actions']):r for r in read('feasibility')}
    assert len(ff)==3072
    res={}
    ledger=[]
    for u,v in [(0,0),(0,1),(1,0),(1,1)]:
        outcomes={}
        for i,g in GOALS:
            a=n[i,g]
            f=correct(a,1) if u else a['action']
            prior=ex[i,g,'calibrated' if u else 'raw']
            assert prior['actions'][0]==f
            sec=s[i,g,f]
            assert sec['messages'][1]['content'].splitlines()[1:10]==[' '.join(row) for row in prior['steps'][0]['grid']]
            k=correct(sec,2) if v else sec['action']
            path=ff[i,g,f,k]
            assert path['step1_hash']==prior['steps'][0]['hash']
            if u==v:assert path['hash']==prior['hash']
            outcomes[i,g]=int(path['success'])
            if u!=v:ledger.append(dict(id=i,goal=g,first_centered=u,second_centered=v,actions=[f,k],success=path['success'],hash=path['hash']))
        res[str(u)+str(v)]=outcomes
    draw=np.random.Generator(np.random.PCG64(121202)).integers(0,48,(20000,48))
    z={k:dict(k=sum(v.values()),n=192,goal={g:sum(v[i,g] for i in IDS) for g in D}) for k,v in res.items()}
    interaction=interval([mean(res['11'][i,g]+res['00'][i,g]-res['01'][i,g]-res['10'][i,g] for g in D) for i in IDS],draw)
    transfer={}
    for val in [True,False]:
        pairs=[k for k in GOALS if (n[k]['action']==n[k[0],OPP[k[1]]]['action'])==val]
        changed=[(i,g) for i,g in pairs if tr[i,g,'patch']['action']!=n[i,g]['action']]
        transfer['agree' if val else 'differ']=dict(n=len(pairs),changes=len(changed),
             moves_to_donor_action=sum(tr[i,g,'patch']['action']==n[i,OPP[g]]['action'] for i,g in changed),
             moves_to_donor_goal=sum(tr[i,g,'patch']['action']==OPP[g] for i,g in changed),
             mean_shift=mean(tr[i,g,'self']['margin']-tr[i,g,'patch']['margin'] for i,g in pairs))
    allpairs=[(b[i,g,'G'],b[i,OPP[g],'X']) for i,g in GOALS]
    def pair_counts(p):
        return dict(n=len(p),both=sum(l['action']==l['goal'] and r['action']==r['goal'] for l,r in p),
                    either=sum(l['action']==l['goal'] or r['action']==r['goal'] for l,r in p))
    binding=dict(all_pairs=pair_counts(allpairs),no_ties=pair_counts([(l,r) for l,r in allpairs if not tied(l) and not tied(r)]),
       by_axis={d:pair_counts([(l,r) for l,r in allpairs if l['goal'] in [d,OPP[d]]]) for d in ['north','east']},
       by_goal={g:sum(b[i,g,m]['action']==g for i in IDS for m in ['G','X']) for g in D})
    return dict(note='After inspection. 00 original both steps, 11 centered both steps. 01 and 10 are offline policy joins with enumerated NLE outcomes. Intervals conditional on fixed offsets; no added confirmatory test.',
        stages=z,difference_of_differences=interaction,donor=transfer,binding=binding,mixed_replays=ledger)
if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    stats=summary();p=O/'decomposition.json'
    if sys.argv[1:]==['--create']:
        with p.open('x') as f:json.dump(stats,f,indent=2);f.write('\n')
    else:assert not sys.argv[1:] and json.loads(p.read_text())==stats
    print('PASS',len(stats.pop('mixed_replays')),json.dumps(stats))
