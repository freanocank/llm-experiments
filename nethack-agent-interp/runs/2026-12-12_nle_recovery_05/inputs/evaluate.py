"""Paired seed-level audit. No ground-truth action is supplied to model-only branches."""
from intervention import *
from policy import C,SCHEMA,PREFIX
from collections import Counter
import itertools,math
def before(r,j):return dict(steps=r['episode']['steps'][:j],status='active')
def rows(n):return records(O/(n+'.jsonl'))
def tied(q):return list(q['logits'].values()).count(max(q['logits'].values()))>1
def margin(q,good):
    if not good or len(good)==4:return None
    return max(q['logits'][k] for k in good)-max(q['logits'][k] for k in D if k not in good)
def tokcheck():
    from transformers import AutoTokenizer
    cfg=C['model']
    root=Path(os.environ.get('LOCAL_MODEL_ROOT',Path.home()/'Models'))/cfg['local_model_root_relative']
    assert all(sha(root/k)==v for k,v in cfg['sha256'].items())
    tok=AutoTokenizer.from_pretrained(root,local_files_only=True)
    template=(root/'chat_template.jinja').read_text()
    def check(q):
        v=tok.apply_chat_template(q['messages'],tools=q['tools'],tokenize=False,chat_template=template,add_generation_prompt=True,enable_thinking=False)
        assert v==q['rendered'] and q['input_ids']==tok.encode(v,add_special_tokens=False)
    return check
def verify_model(q,text,tokenizer):
    assert q['messages']==[dict(role='system',content='你是一个游戏助手。请按用户要求选择下一步。'),dict(role='user',content=text)]
    assert q['tools']==[dict(type='function',function=SCHEMA)] and q['prefix_ids']==PREFIX
    assert q['agent']==dict(type='result',requested=1,actions=[choose(q['logits'])]) and q['action']==choose(q['logits'])
    if tokenizer:tokenizer(q)
def audit(tokenizer=False):
    freeze()
    tc=tokcheck() if tokenizer else None
    ts=load(O/'wild_seeds.json')['fixtures']
    ids=[t['id'] for t in ts]
    data=rows('base')+rows('routes')+rows('patch_routes')
    lookup={(r['id'],r['arm']):r for r in data}
    assert len(set(ids))==32 and len(data)==len(lookup)==288
    log=rows('queries')+rows('patch_queries')
    cache={q['query']:q['result'] for q in log}
    assert len(cache)==len(log)
    seen=set()
    def get(q):
        k=key(q)
        if k not in seen:verify_model(cache[k],q,tc)
        seen.add(k)
        return cache[k]
    patch=patches()
    special={z['id']:z for z in rows('intervene')}
    assert len(special)==len(rows('intervene'))==len(patch)
    hkeys=set()
    allrows=[]
    effects=[]
    with np.load(O/'intervene.npz') as v:
        for t in ts:
            i=t['id'];base=lookup[i,'base'];j=base['trigger']
            assert (j is not None)==(i in special)
            for a in ['base',*AGENTS,'patch']:
                r=lookup[i,a];ep=r['episode']
                assert ep['id']==i and ep['seed']==t['seed'] and r['trigger']==trigger(t,ep)
                assert len(r['actions'])<=8 and ep['status']!='active'
                assert (ep['status']=='goal')==(ep['steps'][-1]['position']==t['goal'])
                for u,(d,z,w) in enumerate(zip(r['actions'],ep['steps'],r['trace'],strict=True)):
                    b=before(r,u)
                    assert position(view(t,b))==tuple(z['origin'])
                    assert d==w['executed']==z['direction'] and z['moved']==(z['origin']!=z['position'])
                    assert w==action(t,b,a,get,patch.get(i))
                if a in ('true','false','patch'):
                    if j is None:assert ep==base['episode']
                    else:
                        assert r['trigger']==j and ep['steps'][:j]==base['episode']['steps'][:j]
                        assert sum(x['flag']!='?' for x in r['trace'])==1
                pts=points(t,ep)
                allrows.append(dict(id=i,arm=a,success=int(ep['status']=='goal'),status=ep['status'],
                    attempts=len(ep['steps']),bumps=sum(not z['moved'] for z in ep['steps']),
                    repeats=len(pts)-len(set(pts)),overrides=sum(x['external'] for x in r['trace']),
                    proposals=sum(x['query'] is not None for x in r['trace'])))
            if j is None:continue
            ep=prefix(base);s=special[i];g=fresh(t,ep);rr=s['raw']
            assert s['trigger']==j and s['new']==g
            for arm in ARMS:
                q=stem(t,ep,arm)
                verify_model(rr[arm],q,tc)
                if not arm.startswith('rev'):
                    origin=get(q)
                    assert all(origin[k]==rr[arm][k] for k in ('input_ids','logits','action','top_id'))
                for l in LAYERS:
                    k=f'{i}_{arm}_{l}'
                    assert v[k].shape==(2560,) and v[k].dtype.str=='<u2' and fingerprint(v[k])==s['hashes'][k]
                    hkeys.add(k)
            for a,b,n in [('true','false',1),('rev_true','rev_false',1),('true','rev_true',3),('false','rev_false',3)]:
                assert sum(u!=w for u,w in zip(rr[a]['input_ids'],rr[b]['input_ids'],strict=True))==n
            candidates={**rr,'base':cache[base['trace'][j]['query']]}
            for z,(a,b,l) in zip(s['patch'],sites(),strict=True):
                assert (a,b,l)==(z['receiver'],z['donor'],z['depth'])
                assert z['action']==choose(z['logits'])
                assert z['events']==[dict(layer=l,site='residual',before=s['hashes'][f'{i}_{a}_{l}'],after=s['hashes'][f'{i}_{b}_{l}'])]
                if a==b or l==32:assert z['logits']==rr[b]['logits'] and z['top_id']==rr[b]['top_id']
                if a!=b:candidates[f'{b}_into_{a}_{l}']=z
            assert patch[i]['agent']['actions']==[patch[i]['action']]
            values={k:dict(action=q['action'],tie=tied(q),novel=int(q['action'] in g),margin=margin(q,g)) for k,q in candidates.items()}
            last=ep['steps'][-1]
            for a in ('base','true','false','patch'):
                r=lookup[i,a];z=r['episode']['steps'][j]
                q=values['true_into_false_24' if a=='patch' else a]
                q['actual']=int(tuple(z['position']) not in points(t,ep))
                assert z['direction']==q['action']
            effects.append(dict(id=i,step=j,kind='return' if last['moved'] else 'still',fresh=g,choices=values))
        assert set(v.files)==hkeys
    assert set(cache)==seen
    return allrows,effects,dict(unique_queries=len(cache),tokens_checked=len(cache)+4*len(effects),tensors=len(hkeys),patches=8*len(effects))
def contrast(x,rng):
    x=np.array(x,dtype=float)
    pos=int((x>0).sum());neg=int((x<0).sum());n=pos+neg
    p=min(1.,2*sum(math.comb(n,k) for k in range(min(pos,neg)+1))/(2**n))
    ci=np.quantile(rng.choice(x,size=(20000,len(x))).mean(1),[.025,.975]).tolist()
    return dict(n=len(x),gains=pos,losses=neg,unchanged=len(x)-n,mean=float(x.mean()),ci=ci,p=p)
def tally(br,effects,meta):
    groups={k:[x for x in br if x['arm']==k] for k in ['base',*AGENTS,'patch']}
    totals={a:{k:sum(x[k] for x in rows) for k in ('success','attempts','bumps','repeats','overrides','proposals')} for a,rows in groups.items()}
    rng=np.random.default_rng(121205)
    def delta(a,b):
        return [x['success']-y['success'] for x,y in zip(groups[a],groups[b],strict=True)]
    hx={'H1':[e['choices']['true']['actual']-e['choices']['false']['actual'] for e in effects],
        'H2':delta('true','false'),'H3':delta('wall','base'),'H4':delta('fresh','wall')}
    stats={h:contrast(x,rng) for h,x in hx.items()}
    floor=0.
    for j,k in enumerate(sorted(stats,key=lambda k:stats[k]['p'])):
        floor=max(floor,min(1.,stats[k]['p']*(4-j)))
        stats[k]['holm']=floor
    main={}
    for label in ['all','still','return']:
        ee=[e for e in effects if label=='all' or e['kind']==label]
        score={}
        for k in effects[0]['choices']:
            vals=[e['choices'][k] for e in ee]
            margins=[v['margin'] for v in vals if v['margin'] is not None]
            score[k]=dict(n=len(vals),ties=sum(v['tie'] for v in vals),new=sum(v['novel'] for v in vals),
                actual=sum(v['actual'] for v in vals) if 'actual' in vals[0] else None,
                avg=float(np.mean(margins)) if margins else None,eligible=len(margins))
        main[label]=score
    diffs={}
    for a,b in [('true','false'),('true','base'),('false','base'),('rev_true','rev_false'),('true','rev_true'),('false','rev_false'),
                *[(f'{b}_into_{a}_{l}',a) for a,b,l in sites() if a!=b]]:
        pairs=[(x['choices'][a],x['choices'][b]) for x in effects]
        no_tie=[(u,v) for u,v in pairs if not (u['tie'] or v['tie'])]
        delta=[u['margin']-v['margin'] for u,v in pairs if u['margin'] is not None]
        diffs[a+'-'+b]=dict(changed=sum(u['action']!=v['action'] for u,v in pairs),clean_n=len(no_tie),
           clean_changed=sum(u['action']!=v['action'] for u,v in no_tie),mean=float(np.mean(delta)) if delta else None,
           plus=sum(d>0 for d in delta),minus=sum(d<0 for d in delta),zero=delta.count(0))
    return dict(meta=meta,arms=totals,tests=stats,at_trigger=main,differences=diffs,episodes=br,events=effects)
if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['create'],['verify'],['tokenizer'])
    doc=tally(*audit(sys.argv[1]=='tokenizer'))
    p=O/'statistics.json'
    if sys.argv[1]=='create':save(p,doc)
    assert doc==load(p)
    print('PASS closed-loop decisions and interventions',doc['meta'])
    print('outcomes',doc['arms'])
    print('statistics',doc['tests'])
