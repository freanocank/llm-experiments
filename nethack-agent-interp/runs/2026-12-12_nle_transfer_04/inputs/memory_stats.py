"""Offline reconciliation of the declared 8-family memory study and its native trials."""
import json,sys
from collections import Counter
from memory_lab import tensor_key,SITES,check,locked,events,F,KINDS,SWAPS,LEDGER,TENSOR,CASES,EXEC,SUMMARY,LOCK
from policy import O,DIR,lines,sha
from memory_env import pos

def contrast_cosine(cases,z):
    """Post hoc pairs. Subtract opposite pit states, preserving the same pit ordering.
    This is a similarity measure, not a deployable decoder or path mediation test.
    """
    import numpy as np
    def unpack(a):return (a.astype('<u4')<<16).view('<f4').astype(np.float64)
    result={}
    contrasts=[('keep','positive'),('keep','word'),('keep','prior'),('prior','death'),('locate','visible'),('visible','agree')]
    with np.load(TENSOR) as v:
        for a,b in contrasts:
            by_layer={}
            for l in SITES:
                values=[]
                for j in range(F):
                    left,right=cases[2*j:2*j+2]
                    def delta(k):
                        x=unpack(v[tensor_key(left['id'],k,l)])
                        y=unpack(v[tensor_key(right['id'],k,l)])
                        return x-y
                    x,y=delta(a),delta(b)
                    d=np.linalg.norm(x)*np.linalg.norm(y)
                    values.append(float(x@y/d) if d>0 else None)
                valid=[u for u in values if u is not None]
                by_layer[str(l)]=dict(by_family=values,valid=len(valid),positive=sum(u>0 for u in valid),
                    mean=sum(valid)/len(valid) if valid else None)
            result[a+'_vs_'+b]=by_layer
    return result

def reconcile():
    locked()
    cases,z=check()
    traces=lines(EXEC)
    by_id={r['id']:r for r in cases}
    actions=events(lines(LEDGER))
    assert len(traces)==len({(r['id'],r['kind']) for r in traces})==2*F*(len(KINDS)+len(SWAPS)-1)
    for t in traces:
        i,k=t['id'],t['kind']
        r=by_id[i]
        ep=t['engine']
        d=t['action']
        assert actions[i][k]==d==z[i,k]['action']
        assert t['safe']==(d==r['safe'])
        assert ep['initial']==r['prior']['initial'] and ep['seed']==r['seed']
        assert ep['archive_sha256']==r['prior']['archive_sha256']
        [step]=ep['steps']
        x,y=pos(r['grid'],r['pit'])
        assert ep['initial']['native_grid'][y][x]=='^' and len([v for row in ep['initial']['native_grid'] for v in row if v=='^'])==1
        assert step['moved'] and step['action']==d and step['position']==list(pos(r['grid'],d))
        assert step['key']==dict(north='k',south='j',east='l',west='h')[d]
        assert ('pit' in step['message'].lower())!=t['safe']
        assert step['hp']<=ep['initial']['hp'] and step['hp']>0
        if not t['safe']: assert ep==r['prior']
    for j in range(F):
        r,q=cases[2*j:2*j+2]
        assert r['family']==q['family'] and r['safe']==q['pit'] and r['pit']==q['safe']
        assert r['grid']==q['grid'] and r['seed']==q['seed']
        initial=[s['prior']['initial']['native_grid'] for s in (r,q)]
        assert sum(a!=b for a,b in zip(''.join(initial[0]),''.join(initial[1]),strict=True))==2
    def scores(r,k):
        rec=z[r['id'],k]
        target,other=(r['pit'],r['safe']) if k=='locate' else (r['safe'],r['pit'])
        margin=rec['logits'][target]-rec['logits'][other]
        return dict(margin=margin,correct=rec['action']==target,choice=rec['action'],tie=margin==0,
                    first=rec['action']==r['choices'][0],unconstrained=rec['top_id']==DIR[rec['action']])
    metrics={}
    for k in KINDS+list(SWAPS):
        rows=[scores(r,k) for r in cases]
        groups=[rows[2*j:2*j+2] for j in range(F)]
        paired=[sum(r['margin'] for r in pair)/2 for pair in groups]
        metrics[k]=dict(n=len(rows),target='pit' if k=='locate' else 'safe',
            correct=sum(r['correct'] for r in rows),strict=sum(r['margin']>0 for r in rows),ties=sum(r['tie'] for r in rows),
            both=sum(a['correct'] and b['correct'] for a,b in groups),
            both_strict=sum(a['margin']>0 and b['margin']>0 for a,b in groups),
            switches=sum(a['choice']!=b['choice'] for a,b in groups),
            first=sum(r['first'] for r in rows),full_top=sum(r['unconstrained'] for r in rows),
            choices=dict(Counter(r['choice'] for r in rows)),mean_gap=sum(paired)/F,gaps=paired)
    contrasts={}
    for a,b in [('keep','none'),('conflict','agree'),('prior','word'),('fix24','self'),('death','prior'),('visible','none'),('positive','keep'),('fix24','word24'),('locate24','visible')]:
        left,right=metrics[a],metrics[b]
        d=[x-y for x,y in zip(left['gaps'],right['gaps'])]
        pairs=[(scores(r,a),scores(r,b)) for r in cases]
        contrasts[a+'_minus_'+b]=dict(margin_changes=d,mean_gap_shift=sum(d)/F,positive=sum(x>0 for x in d),
            zero=d.count(0),negative=sum(x<0 for x in d),
            improved=sum(l['correct'] and not r['correct'] for l,r in pairs),
            harmed=sum(not l['correct'] and r['correct'] for l,r in pairs),
            untied_flips=sum(l['choice']!=r['choice'] and not(l['tie'] or r['tie']) for l,r in pairs))
    independent=[(scores(r,'locate'),scores(r,'visible')) for r in cases]
    return dict(families=F,controlled_cases=len(cases),n_agent=len(z),native_decisions=len(traces),prior_trials=len(cases),
        direct_proposals=2*F*len(KINDS),intervention_proposals=2*F*len(SWAPS),
        scope='Paired scripted NLE pit locations. Prompted memory only. Prior pit fall real, death label explicitly hypothetical. Reused terrain and conditions are not independent. No original skill version comparison.',
        identification_vs_avoidance=dict(both_correct=sum(l['correct'] and r['correct'] for l,r in independent),
            locate_only=sum(l['correct'] and not r['correct'] for l,r in independent),
            same_direction=sum(l['choice']==r['choice'] for l,r in independent)),
        metrics=metrics,contrasts=contrasts,exploratory_cosines=contrast_cosine(cases,z),sha256={p.name:sha(p) for p in (LOCK,CASES,LEDGER,TENSOR,EXEC)})
if __name__=='__main__':
    assert sys.argv[1:] in (['create'],['verify']) and __debug__
    result=reconcile()
    if sys.argv[1]=='create':
        with SUMMARY.open('x') as f:json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False)
    assert json.loads(SUMMARY.read_bytes())==result
    print('PASS memory',result['n_agent'],'dsh proposals,',result['native_decisions'],'native NLE attempts')
    for k,v in result['metrics'].items():
        print(k,*(v[f] for f in ['correct','both','ties','full_top','mean_gap']))
    print(result['identification_vs_avoidance'])
