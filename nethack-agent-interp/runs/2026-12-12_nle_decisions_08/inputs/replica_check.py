"""Recompute local cross-model descriptive contrasts for Study 08. No inference."""
from itertools import combinations, permutations
from statistics import mean
from collections import Counter
import sys
import json
from replica import (ORDERS,ARMS,STYLE,LOCK,I,O,TOKENS,SPECS,PINS,subset,check_one,
                     frozen,local_files,model_id,tok_for,jobs,paths,sha,lines,write)
DIRS=tuple(TOKENS)
OPP={'north':'south','south':'north','east':'west','west':'east'}
DEST=O/'replica.json'

def read(tag,full=False):
    tasks=subset()
    data,meta=paths(tag)
    m=json.loads(meta.read_bytes())
    assert m['model']==model_id(tag) and m['local_sha256']==PINS[tag]
    assert m['sha256']=={p.name:sha(p) for p in [data,LOCK]}
    rt=m['runtime']
    assert rt['batch']==1 and rt['device']=='MPS' and rt['dtype']==SPECS[tag][1]
    assert (rt['attention'],rt['padding'],rt['use_cache'])==('sdpa',False,False)
    if full:
        assert local_files(tag)==m['local_sha256']
        tok=tok_for(tag)
    else:tok=None
    records={}
    for job,r in zip(jobs(),lines(data),strict=True):
        check_one(tag,job,r,tok)
        i,o,a,_=job
        assert (i,o,a) not in records
        records[i,o,a]=r
    assert len(records)==72
    return tasks,records,{p.name:sha(p) for p in [data,meta,LOCK]}

def span(a,b):
    # Single minimal bounding interval. Interior tokens may coincide.
    assert a!=b
    pre=0
    for i,j in zip(a,b):
        if i!=j:break
        pre+=1
    end1,end2=len(a),len(b)
    while end1>pre and end2>pre and a[end1-1]==b[end2-1]:
        end1-=1;end2-=1
    return dict(start1=pre+1,left=a[pre:end1],right=b[pre:end2],lengths=[len(a),len(b)])

def compare(t,x,y):
    goal=t['axis']
    cue='west' if goal in ('north','south') else 'north'
    a,b=x['action'],y['action']
    def one(z):
        logits=z['logits']
        def margin(w):return logits[w]-max(v for k,v in logits.items() if w!=k)
        top=[k for k in DIRS if logits[k]==max(logits.values())]
        return dict(pick=z['action'],top=top,feasible=z['action']==goal,
                    word=z['action']==cue,goal_margin=margin(goal),cue_margin=margin(cue),
                    goal_opposite=logits[goal]-logits[OPP[goal]],outside=z['top_id'] not in TOKENS.values())
    first,second=one(x),one(y)
    assert all(z['feasible']==(len(t['reference'][z['pick']]['path'])<=t['distance']) for z in [first,second])
    return dict(id=t['id'],axis=goal,distance=t['distance'],cue=cue,
                group='NS' if cue=='west' else 'EW',first=first,second=second,
                tokens=span(x['input_ids'][:x['prompt_length']],y['input_ids'][:y['prompt_length']]),
                ties=len(first['top'])>1 or len(second['top'])>1,
                changed=a!=b,loss=a==goal!=b,gain=a!=goal==b,
                wrong_to_wrong=a!=b and goal not in (a,b),
                **{k+'_change':second[k]-first[k] for k in ('goal_margin','cue_margin','goal_opposite')})

def brief(rows):
    result=dict(n=len(rows))
    for k in ('changed','loss','gain','wrong_to_wrong','ties'):
        result[k]=sum(z[k] for z in rows)
    for side in ('first','second'):
        result[side]=dict(actions=dict(Counter(r[side]['pick'] for r in rows)),
              **{k:sum(r[side][k] for r in rows) for k in ('feasible','word','outside')},
              tied=sum(len(r[side]['top'])>1 for r in rows))
    for k in ('goal_margin_change','cue_margin_change','goal_opposite_change'):
        result[k]=mean(z[k] for z in rows) if rows else None
    result['loss_ids']=[r['id'] for r in rows if r['loss']]
    result['gain_ids']=[r['id'] for r in rows if r['gain']]
    assert result['changed']==result['loss']+result['gain']+result['wrong_to_wrong']
    assert result['first']['feasible']-result['second']['feasible']==result['loss']-result['gain']
    return result

def summarize(rows):
    metrics={'changed':[],'loss':[],'gain':[],'net_loss':[]}
    for order in permutations(DIRS):
        def pick(z):return next(d for d in order if d in z['top'])
        p=[(r['axis'],pick(r['first']),pick(r['second'])) for r in rows]
        loss=sum(a==g!=b for g,a,b in p);gain=sum(a!=g==b for g,a,b in p)
        metrics['changed'].append(sum(a!=b for g,a,b in p))
        metrics['loss'].append(loss);metrics['gain'].append(gain)
        metrics['net_loss'].append(loss-gain)
    return dict(all=brief(rows),untied=brief([r for r in rows if not r['ties']]),
                ranges_across_fixed_priority={k:[min(v),max(v)] for k,v in metrics.items()})

def analyze(tag,full=False):
    tasks,records,h=read(tag,full)
    order_arms=[((o,a),(o,b)) for o in ORDERS for a,b in combinations(ARMS,2)]
    order_arms+=[(('xy',a),('yx',a)) for a in ARMS]
    result={}
    for (o,a),(p,b) in order_arms:
        rows=[compare(t,records[t['id'],o,a],records[t['id'],p,b]) for t in tasks]
        groups={k:summarize([r for r in rows if r['group']==k]) for k in ('NS','EW')}
        result[f'{o}_{a}__{p}_{b}']=dict(all=summarize(rows),**groups,cases=rows)
    return dict(model=model_id(tag),files=h,contrasts=result),records

def create(full=False):
    frozen()
    report=dict(style=STYLE,models={},instructions='Exploratory repeated starts, N=12 per contrast, 6 per goal axis. No pooling across clauses. Top-score ties resolved by lowest direction token ID. Token spans are 1-based after stripping the 17-token JSON prefix. Each span contains the entire differing interval including any intervening matching tokens.')
    match={}
    for tag in SPECS:
        report['models'][tag],rows=analyze(tag,full)
        for k,v in rows.items():
            values=[v[f] for f in ('messages','tools','rendered','input_ids','candidate_ids')]
            assert match.setdefault(k,values)==values
    return report

def display(tag,model):
    print(tag,'first->second  n  changed  lost  gained  wrong-switch  ties  goal_before/after  cue_before/after  untied_n/untied_loss/untied_gain')
    for name,z in model['contrasts'].items():
        for group in ('all','NS','EW'):
            u=z[group]['untied'];x=z[group]['all']
            print(name,group,*(x[k] for k in ('n','changed','loss','gain','wrong_to_wrong','ties')),
                  *(str(x['first'][k])+'/'+str(x['second'][k]) for k in ('feasible','word')),
                  str(u['n'])+'/'+str(u['loss'])+'/'+str(u['gain']))

if __name__=='__main__':
    assert __debug__ and len(sys.argv)==2
    how=sys.argv[1]
    if how in SPECS:
        frozen()
        result,_=analyze(how)
        display(how,result)
    else:
        assert how in ('create','verify','full')
        doc=create(how=='full')
        if how=='create' and not DEST.exists():write(DEST,doc)
        assert doc==json.loads(DEST.read_bytes())
        for tag,m in doc['models'].items():display(tag,m)
    print('PASS replica',how)
