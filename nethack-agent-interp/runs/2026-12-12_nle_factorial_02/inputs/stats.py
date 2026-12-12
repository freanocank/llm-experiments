"""Map-level paired estimands, primary tests and descriptive diagnostics."""
import csv,io,json,math,sys,statistics
from collections import Counter
from itertools import product
import numpy as np
from policy import O,DIR,lines,choose,parse
from study import D,OPP,correct,fit
from lock import check,extra

IDS=[f't{j:02d}' for j in range(48)]
GOALS=list(product(IDS,D))
ARMS=['raw','calibrated','forced_raw','forced_calibrated']
SITES=['base','self','early','patch','random0','random1','random2','same','last']
def read(k):return lines(O/(k+'.jsonl'))
def index(rows,keys=('id','goal')):
    out={tuple(a[k] for k in keys):a for a in rows}
    assert len(rows)==len(out)
    return out
def margin(a,g):return a['logits'][g]-a['logits'][OPP[g]]
def tied(a):
    z=list(a['logits'].values())
    return z.count(max(z))>1
def mean(xx):return statistics.fmean(xx)
def sign(p,n):
    m=p+n
    return min(1.,2*sum(math.comb(m,j) for j in range(1+min(p,n)))/2**m)
def holm(pp):
    values=[None]*len(pp)
    prev=0.
    for j,i in enumerate(sorted(range(len(pp)),key=pp.__getitem__)):
        values[i]=prev=min(1.,max(prev,pp[i]*(len(pp)-j)))
    return values
def interval(values,draw):
    x=np.array(values,dtype=np.float64)
    assert x.shape==(48,) and np.isfinite(x).all()
    return dict(mean=float(x.mean()),median=float(np.median(x)),
        ci95=np.quantile(x[draw].mean(axis=1),[.025,.975]).tolist(),positive=int(sum(x>0)),
        negative=int(sum(x<0)),zero=int(sum(x==0)))
def counts(bits):
    x=list(bits)
    return dict(k=sum(map(int,x)),n=len(x),rate=mean(x))
def by_goal(b):
    return {g:sum(b[i,g] for i in IDS) for g in D}
def map_summary(b,draw):
    assert set(b)==set(GOALS)
    return dict(**counts(b.values()),by_goal=by_goal(b),all4=sum(all(b[i,g] for g in D) for i in IDS),
        map_ci95=interval([mean(b[i,g] for g in D) for i in IDS],draw)['ci95'])
def contrast(a,b,draw):
    return interval([mean(int(a[i,g])-int(b[i,g]) for g in D) for i in IDS],draw)
def primary_table(values,draw):
    names=['position','transfer','arrival','binding']
    tests={name:interval([values[i][name] for i in IDS],draw) for name in names}
    for t in tests.values():t['p']=sign(t['positive'],t['negative'])
    for t,h in zip(tests.values(),holm([r['p'] for r in tests.values()]),strict=True):t['holm']=h
    return tests
def accuracy(data,center=False):
    return {key:(correct(r,1) if center else r['action'])==key[1] for key,r in data.items()}
def decisions(data,draw):
    assert set(data)==set(GOALS)
    result={}
    for c in [False,True]:
        a={k:(correct(x,1) if c else x['action']) for k,x in data.items()}
        hits=accuracy(data,c)
        result['centered' if c else 'raw']=dict(**map_summary(hits,draw),selected=dict(Counter(a.values())),
            opposite=sum(a[i,g]==OPP[g] for i,g in GOALS),
            matrix={g:{d:sum(a[i,g]==d for i in IDS) for d in D} for g in D})
    result['paired_gain']=contrast(accuracy(data,True),accuracy(data),draw)
    result['ties']=sum(tied(x) for x in data.values())
    result['outside_choices']=sum(x['top_id'] not in DIR.values() for x in data.values())
    result['lengths_differ_within_map']=sum(len({len(data[i,g]['input_ids']) for g in D})>1 for i in IDS)
    result['margin']=interval([mean(margin(data[i,g],g) for g in D) for i in IDS],draw)
    return result
def alt_choices(a,st,cal):
    bias=json.loads((O/'calibration.json').read_text())[str(st)]
    scores={d:z-(bias[d] if cal else 0) for d,z in a['logits'].items()}
    return [d for d in D if scores[d]==max(scores.values())]
def compute():
    assert check()
    for sub in ['transfer','execute','probe']:extra(sub,False)
    draw=np.random.Generator(np.random.PCG64(121202)).integers(0,48,size=(20000,48))
    a=index(read('neutral'))
    second=index(read('steps'),('id','goal','first'))
    b=index(read('binding'),('id','goal','mark'))
    x=index(read('executions'),('id','goal','arm'))
    t=index(read('transfer'),('id','goal','kind'))
    h=index(read('factorial'),('id','goal','hint'))
    c=index(read('compact'))
    free=index(read('free'))
    assert [len(d) for d in (a,b,x,t,h,c,free)]==[192,384,768,1728,768,192,48]
    assert fit(read('dev'))==json.loads((O/'calibration.json').read_text())
    assert all(x[i,g,arm]['success']==(x[i,g,arm]['actions']==[g,g]) for i,g,arm in x)
    def values(i,g):
        item=a[i,g]
        before=margin(item,g)
        noise=mean(t[i,g,'random'+str(k)]['margin'] for k in range(3))
        after=t[i,g,'patch']['margin']
        return dict(id=i,goal=g,raw=item['action'],calibrated=correct(item,1),
            position=before,noise=noise,patched=after,transfer=noise-after,
            arrival=int(x[i,g,'calibrated']['success'])-int(x[i,g,'raw']['success']),
            binding=mean(margin(b[i,g,m],g) for m in ('G','X')),
            raw_path=' '.join(x[i,g,'raw']['actions']),calibrated_path=' '.join(x[i,g,'calibrated']['actions']),
            raw_success=int(x[i,g,'raw']['success']),calibrated_success=int(x[i,g,'calibrated']['success']),
            patch_action=t[i,g,'patch']['action'],patch_tie=int(tied(t[i,g,'patch'])),
            raw_tie=int(tied(item)))
    trial={(i,g):values(i,g) for i,g in GOALS}
    maps={i:{k:mean(trial[i,g][k] for g in D) for k in ('position','transfer','arrival','binding')} for i in IDS}
    primary=primary_table(maps,draw)
    arrival={}
    hits={}
    for k in ARMS:
        hits[k]={(i,g):x[i,g,k]['success'] for i,g in GOALS}
        arrival[k]=dict(**map_summary(hits[k],draw),clean=sum(x[i,g,k]['clean'] for i,g in GOALS),
                        stops=dict(Counter(x[i,g,k]['stop'] for i,g in GOALS)))
    # The only successful action sequence is [g,g]. Forced observations supply
    # second-step scores even if a different tie-break changed the first action.
    tiers={}
    for arm in ARMS:
        cal='calibrated' in arm
        forced='forced' in arm
        lower,upper,uniform=[],[],[]
        for i,g in GOALS:
            aa=[g] if forced else alt_choices(a[i,g],1,cal)
            bb=alt_choices(second[i,g,g],2,cal)
            lower.append(aa==bb==[g])
            upper.append(g in aa and g in bb)
            uniform.append((g in aa and g in bb)/(len(aa)*len(bb)))
        tiers[arm]=dict(worst=sum(lower),best=sum(upper),uniform_expected=sum(uniform))
    arrival['any_tie_rule']=tiers
    arrival['forced_gain']=contrast(hits['forced_calibrated'],hits['forced_raw'],draw)
    arrival['paired']=dict(Counter(str(int(hits['raw'][k]))+str(int(hits['calibrated'][k])) for k in GOALS))
    for i,g in GOALS:assert t[i,g,'self']['margin']==margin(a[i,g],g)
    sites={}
    for j in SITES:
        z={(i,g):t[i,g,j] for i,g in GOALS}
        sites[j]=dict(shift=interval([mean(margin(a[i,g],g)-z[i,g]['margin'] for g in D) for i in IDS],draw),
            switches=sum(z[k]['action']!=a[k]['action'] for k in GOALS),
            switches_untied=sum(z[k]['action']!=a[k]['action'] and not tied(z[k]) and not tied(a[k]) for k in GOALS),
            ties=sum(tied(r) for r in z.values()),
            goal=sum(z[i,g]['action']==g for i,g in GOALS),
            donor_goal=sum(z[i,g]['action']==OPP[g] for i,g in GOALS),
            to_opposite=sum(z[i,g]['action']==OPP[g]!=a[i,g]['action'] for i,g in GOALS),
            by_goal_away={g:mean(margin(a[i,g],g)-z[i,g]['margin'] for i in IDS) for g in D})
    same_choice=[(i,g) for i,g in GOALS if a[i,g]['action']==a[i,OPP[g]]['action']]
    same_choice_stats=dict(n=len(same_choice),switches=sum(t[i,g,'patch']['action']!=a[i,g]['action'] for i,g in same_choice),
        mean_shift=mean(margin(a[i,g],g)-t[i,g,'patch']['margin'] for i,g in same_choice) if same_choice else None)
    matrix={}
    for hint in D:
        matrix[hint]={g:sum(h[i,g,hint]['action']==g for i in IDS) for g in D}
    hint_margin=interval([mean(margin(h[i,g,d],g) for g in D for d in D) for i in IDS],draw)
    cues={}
    for name,predicate in [('all',lambda g,d:True),('matched',lambda g,d:g==d),('opposite',lambda g,d:OPP[g]==d),('orthogonal',lambda g,d:d not in [g,OPP[g]])]:
        z=[v for (i,g,d),v in h.items() if predicate(g,d)]
        cues[name]=dict(n=len(z),correct=sum(v['action']==v['goal'] for v in z),follow=sum(v['action']==v['hint'] for v in z),ties=sum(tied(v) for v in z))
    cues.update(crossed_correct=matrix,position_at_fixed_hint=hint_margin,
        hint_at_fixed_goal=interval([mean(margin(h[i,g,d],d) for g in D for d in D) for i in IDS],draw),
        action_varies_for_fixed_hint=sum(len({h[i,g,d]['action'] for g in D})>1 for i in IDS for d in D))
    pairs=[(b[i,g,'G'],b[i,OPP[g],'X']) for i,g in GOALS]
    binding=dict(correct=sum(v['action']==v['goal'] for v in b.values()),n=len(b),pairs=len(pairs),
       both=sum(l['action']==l['goal'] and r['action']==r['goal'] for l,r in pairs),
       changed=sum(l['action']!=r['action'] for l,r in pairs),
       ties=sum(tied(v) for v in b.values()),by_mark={m:sum(b[i,g,m]['action']==g for i,g in GOALS) for m in ['G','X']},
       by_axis={d:mean(mapside['binding'] for (_,g),mapside in trial.items() if g in [d,OPP[d]]) for d in ['north','east']})
    free_stats=dict(n=len(free),valid=sum(v['action'] is not None for v in free.values()),
       correct=sum(v['action']==v['goal'] for v in free.values()),agree=sum(v['action']==a[k]['action'] for k,v in free.items()),
       forced_correct=sum(a[k]['action']==k[1] for k in free),different=[list(k) for k,v in free.items() if a[k]['action']!=v['action']])
    results=dict(unit='48 NLE maps, 4 goals each. All intervals resample maps together.',primary=primary,
        neutral=decisions(a,draw),compact=decisions(c,draw),neutral_minus_compact=contrast(accuracy(a),accuracy(c),draw),
        arrival=arrival,transfer=sites,opposite_same_action=same_choice_stats,cues=cues,binding=binding,free=free_stats)
    return results,list(trial.values()),[dict(id=i,**v) for i,v in maps.items()]

def as_csv(rows):
    buf=io.StringIO(newline='')
    w=csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()
def main():
    if not __debug__:raise SystemExit('Assertions required')
    result,trials,maps=compute()
    for name,blob in [('statistics.json',json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2)+'\n'),
                      ('per_goal.csv',as_csv(trials)),('per_map.csv',as_csv(maps))]:
        if sys.argv[1:]==['--create']:
            with (O/name).open('x') as f:f.write(blob)
        else:assert not sys.argv[1:] and (O/name).read_text()==blob
    print('PASS',json.dumps(result['primary']))
if __name__=='__main__':main()
