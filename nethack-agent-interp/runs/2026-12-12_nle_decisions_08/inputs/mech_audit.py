"""Offline verification and analysis for O16 replacement. No GPU or model required."""
from mech import *
from mech_design import PLAN,verify
from mech_extra import NEWV,NEW,EXTRA,new,old,files
from statistics import mean
from collections import defaultdict,Counter
from math import comb

def loadbank(path,n):
    with np.load(path,allow_pickle=False) as block:
        assert len(block.files)==n==len(set(block.files))
        out={}
        for k,v in block.items():
            assert v.dtype==np.dtype('<u2') and v.shape==(4096 if k.endswith('heads') else 2560,)
            assert np.isfinite(floatbits(v)).all()
            out[k]=v
        return out

def preload(mode):
    verify('verify')
    assert files(mode)==read(O/f'mech_{mode}_lock.json')['hashes']
    if mode=='extra':
        ts,data=source()
        bank=loadbank(VECTORS,2880)
        s=lines(SCREEN)
        picks=select(s,data['c25'],bank)
        assert read(PICK)['result']==picks
        def specs():
            yield SCREEN,[('c25',j) for j in screenjobs()]
            order=['c25','c37']+[i for i in data if i not in ('c25','c37')]
            yield TRIALS,[(i,j) for i in order for j in jobs(i,picks['chosen'])]
            yield EXTRA,[(i,j) for i,r,arms,q in old() for j in q]
        cols=('edit','same')
    else:
        import study
        ts={t['id']:t for t in study.fixtures()}
        batch=list(new())
        assert len(batch)==48
        data={i:r for i,r,arms,q in batch}
        bank=loadbank(NEWV,288)
        def specs():
            yield NEW,[(i,j) for i,r,arms,q in batch for j in q]
        cols=('same',)
    rows={};h={}
    for p,planned in specs():
        h[p.name]=sha(p)
        for row,(i,(a,b,l,k)) in zip(lines(p),planned,strict=True):
            assert [row[x] for x in ('id','recipient','donor','layer','site')]==[i,a,b,l,k]
            assert row['events']==[dict(layer=l,site=k,before=fingerprint(vec(bank,i,a,l,k)),after=fingerprint(vec(bank,i,b,l,k)))]
            assert set(row['logits'])==set(DIR) and row['action']==choose(row['logits'])
            if l==32 or a==b:assert all(row[x]==data[i][b][x] for x in ('action','top','top_id','logits'))
            assert (i,a,b,l,k) not in rows
            rows[i,a,b,l,k]=row
    assert len(rows)==(2718 if mode=='extra' else 1824)
    def tie(z):return sum(v==max(z['logits'].values()) for v in z['logits'].values())>1
    grouped=defaultdict(list)
    for i,r in data.items():
        task=ts[i.split('_')[0]]
        g=task['axis']
        layers=[(20,k) for k in HEADS]+[(24,'residual')]
        if mode=='extra':layers+= [(4,'attn'),(12,'mlp')]
        for e in cols:
            x=r['base'];y=r[e]
            for a,b in [(e,'base'),('base',e)]:
                for l,k in layers:
                    z=rows[i,a,b,l,k]
                    recipient=r[a]
                    item=dict(id=i,goal=g,distance=task['distance'],base=x['action'],perturbed=y['action'],
                        before=recipient['action'],after=z['action'],was_right=recipient['action']==g,now_right=z['action']==g,
                        base_margin=gap(x,g),perturbed_margin=gap(y,g),post_margin=gap(z,g),
                        baseline_tied=tie(x) or tie(y),post_tied=tie(z),
                        margin_gain=gap(z,g)-gap(recipient,g),
                        abs_to_base=abs(gap(z,g)-gap(x,g)),
                        change_norm=diffnorm(bank,i,a,b,l,k))
                    style='prior' if mode=='extra' else r['style']
                    grouped[style,e,'restore' if b=='base' else 'induce',f'{l}_{k}'].append(item)
    return rows,grouped,h

def stats(sub):
    n=len(sub)
    if n==0:return dict(n=n)
    return dict(n=n,ties=sum(v['post_tied'] for v in sub),changed=sum(v['before']!=v['after'] for v in sub),
      before_correct=sum(v['was_right'] for v in sub),after_correct=sum(v['now_right'] for v in sub),
      restored=sum(not v['was_right'] and v['now_right'] for v in sub),
      damaged=sum(v['was_right'] and not v['now_right'] for v in sub),
      wrong_to_wrong=sum(not v['was_right'] and not v['now_right'] and v['before']!=v['after'] for v in sub),
      strict_target=sum(v['post_margin']>0 for v in sub),
      avg_signed_gain=mean(v['margin_gain'] for v in sub),avg_abs_to_base=mean(v['abs_to_base'] for v in sub),
      mean_norm=mean(v['change_norm'] for v in sub))

def strata(sub):
    out={}
    for name,f in [('all',lambda v:True),('lost',lambda v:v['base']==v['goal']!=v['perturbed']),
                   ('perturbed_correct',lambda v:v['perturbed']==v['goal']),
                   ('both_wrong',lambda v:v['goal'] not in (v['base'],v['perturbed'])),
                   ('north',lambda v:v['goal']=='north'),('south',lambda v:v['goal']=='south')]:
        vals=[v for v in sub if f(v)]
        out[name]=dict(full=stats(vals),strict=stats([v for v in vals if not(v['post_tied'] or v['baseline_tied'])]))
    return out
def sign(vals):
    pos=sum(x>0 for x in vals);neg=sum(x<0 for x in vals);n=pos+neg
    return dict(positive=pos,negative=neg,zero=len(vals)-n,mean=mean(vals),
      p=sum(comb(n,i) for i in range(pos,n+1))/(2**n) if n else 1.)
def compare(a,b):
    d={};geos=defaultdict(list)
    for x,y in zip(a,b,strict=True):
        assert x['id']==y['id'] and x['base_margin']==y['base_margin']
        delta=y['abs_to_base']-x['abs_to_base']
        d[x['id']]=delta
        geos[x['goal']+str(x['distance'])].append(delta)
    out=sign(list(d.values()))
    assert len(geos)==6 and len(set(map(len,geos.values())))==1
    means={k:mean(x) for k,x in geos.items()}
    out.update(geometry=sign(list(means.values())),by_geometry=means,by_start=d)
    return out
def holm(gs):
    prev=0.
    for j,v in enumerate(sorted(gs.values(),key=lambda t:t['p'])):
        prev=max(prev,min(1.,v['p']*(2-j)))
        v.update(holm=prev,supported=prev<=.05 and v['mean']>0)

def diagnostics(mode,groups,ledger):
    # Post-hoc only. Keep exact ties in a global priority sensitivity analysis.
    from itertools import permutations
    if mode=='extra':data=source()[1]
    else:data={i:r for i,r,a,s in new()}
    summaries={}
    def top(z,priority):return max(priority,key=z['logits'].get)
    for style,arm in ([('prior','edit'),('prior','same')] if mode=='extra' else [('dual','same'),('route','same')]):
        key=style+'_'+arm
        block=summaries[key]=dict(by_priority={},head_order={})
        for k in ('20_h12','20_h16','24_residual'):
            l,site=k.split('_')
            rows=groups[style,arm,'restore',k]
            outcomes=[]
            for priority in permutations(DIR):
                lost=[];rescued=[];damage=[]
                for r in rows:
                    i=r['id'];axis=r['goal']
                    base=top(data[i]['base'],priority)
                    changed=top(data[i][arm],priority)
                    response=top(ledger[i,arm,'base',int(l),site],priority)
                    if base==axis!=changed:
                        lost.append(i)
                        if response==axis:rescued.append(i)
                    if changed==axis!=response:damage.append(i)
                outcomes.append(dict(lost=lost,rescued=rescued,damaged=damage))
            bysite=block['by_priority'][k]={}
            for quantity in ('lost','rescued','damaged'):
                lengths=[len(x[quantity]) for x in outcomes]
                always=sorted(set.intersection(*(set(x[quantity]) for x in outcomes)))
                bysite[quantity]=dict(low=min(lengths),high=max(lengths),always=always)
        subsets=('all','outside_c25_c37') if mode=='extra' else ('all',)
        for subset in subsets:
            heads={}
            for head in HEADS:
                vals=groups[style,arm,'restore','20_'+head]
                if subset!='all':vals=[v for v in vals if v['id'] not in ('c25','c37')]
                heads[head]=mean(v['abs_to_base'] for v in vals)
            block['head_order'][subset]=sorted(heads.items(),key=lambda z:(z[1],z[0]))
    # Keep list form for exact round-trip checks.
    return json.loads(json.dumps(summaries,allow_nan=False))

def compute(mode):
    ledger,groups,h=preload(mode)
    out=dict(source_hashes=h,interventions=len(ledger),identity=sum(a==b for i,a,b,l,k in ledger),
             final_readout=sum(l==32 for i,a,b,l,k in ledger),groups={},candidate_control={},paired={})
    if mode=='extra':
        out['screen']=read(PICK)['result']
    for (style,arm,direction,site),sub in groups.items():
        key='_'.join([style,arm,direction])
        out['groups'].setdefault(key,{})[site]=strata(sub)
        if site in ('20_h12','20_h16','24_residual','4_attn','12_mlp'):
            out['paired'][key+'_'+site]=sub
    for style,arm in ([('prior','edit'),('prior','same')] if mode=='extra' else [('dual','same'),('route','same')]):
        key=style+'_'+arm+'_restore_20_'
        out['candidate_control'][style+'_'+arm]=compare(out['paired'][key+'h12'],out['paired'][key+'h16'])
    if mode=='new':
        holm(out['candidate_control'])
        holm({k:v['geometry'] for k,v in out['candidate_control'].items()})
    out['post_hoc']=diagnostics(mode,groups,ledger)
    return out

if __name__=='__main__':
    mode,phase=sys.argv[1:]
    assert __debug__ and mode in ('extra','new') and phase in ('create','verify')
    result=compute(mode)
    p=O/('mech_'+mode+'_summary.json')
    if phase=='create':save(p,result)
    assert read(p)==result
    print('PASS',mode,phase,result['interventions'],'interventions,',result['identity'],'identity,',result['final_readout'],'final readout')
    for k,x in result['candidate_control'].items():
        print(k,{j:v for j,v in x.items() if j not in ('by_start','geometry','by_geometry')})
