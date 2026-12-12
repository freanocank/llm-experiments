"""Join newly walked L24 continuations to the four native potential next steps."""
from evaluate import *
def report():
    trials=load(O/'cases.json')['cases'];post=rows('handoff_routes')
    assert len(post)==128
    post={(z['id'],z['arm']):z for z in post}
    actual={(r['id'],r['arm']):r for r in rows('ceiling_paths')}
    choices=Counter();types={};native=Counter();fresh=Counter();same=Counter()
    detail=[]
    for c in trials:
        j=c['trigger'];i=c['id']
        if j is None:continue
        opts=c['directions']
        feasible={k for k,x in opts.items() if x['can_reach']}
        novel={k for k,x in opts.items() if x['fresh']}
        assert set(c['observed_good'])==novel
        dirs=dict(c['next'])
        for arm in ['repair','corrupt','inverted','word']:
            q=post[i,arm];k=q['actions'][j]
            assert q['episode']['steps'][j]==actual[i,'force_'+k]['suffix'][0]
            if arm in dirs:assert dirs[arm]==k
            dirs[arm]=k
        for a,k in dirs.items():
            native[a]+=k in feasible
            fresh[a]+=k in novel
            same[a]+=k==dirs['base']
        if not feasible:label='budget'
        elif not feasible&novel:label='must_return'
        elif dirs['valid'] not in feasible:label='wrong_new'
        else:label='compatible'
        types.setdefault(label,[]).append(i)
        choices[str(int(dirs['base'] in feasible))+str(int(dirs['valid'] in feasible))]+=1
        detail.append(dict(id=i,directions=dirs,category=label,reachable=sorted(feasible),novel=sorted(novel)))
    # Different order vector traversals must not be counted as independent episodes.
    score=load(O/'handoff_summary.json')
    for k,v in score.items():assert v['new']==fresh[k]
    return dict(first_step_compatible=dict(native),new=dict(fresh),same_as_base=dict(same),patterns=dict(choices),groups=types,details=detail)
if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['create'],['verify'])
    d=report()
    if sys.argv[1]=='create':save(O/'downstream.json',d)
    assert load(O/'downstream.json')==d
    print('PASS four-way native branches', {k:v for k,v in d.items() if k!='details'})
