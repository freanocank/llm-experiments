"""Recompute primary tests and map each proposed action to a measured NLE path."""
from collections import Counter
import math,json,statistics,io,sys
import numpy as np
from policy import O,I,lines,write,ARMS,DIR,PREFIX,question,parse,choose,SCHEMA,sha
from lock import check

def read(name):return lines(O/(name+'.jsonl'))
def index(rows,*keys):
    x={tuple(r[k] for k in keys):r for r in rows}
    assert len(x)==len(rows)
    return x
def rate(values):
    n=len(values)
    m=sum(map(int,values))
    assert n and all(x in (0,1) for x in values)
    p=m/n
    z=1.959963984540054
    d=1+z*z/n
    center=(p+z*z/(2*n))/d
    delta=z/d*math.sqrt((p*(1-p)+z*z/(4*n))/n)
    return dict(k=m,n=n,rate=p,wilson95=[max(0,center-delta),min(1,center+delta)])
def exact(pos,neg):
    n=pos+neg
    return min(1.,2*sum(math.comb(n,j) for j in range(min(pos,neg)+1))/(2**n))
def holm(ps):
    out=[0]*len(ps)
    prev=0.
    for j,k in enumerate(sorted(range(len(ps)),key=ps.__getitem__)):
        out[k]=prev=min(1.,max(prev,(len(ps)-j)*ps[k]))
    return out
def compare(d,ix):
    x=np.asarray(d,dtype=np.float64)
    assert x.shape==(64,) and np.isfinite(x).all()
    boot=x[ix].mean(axis=1)
    return dict(mean=float(x.mean()),median=float(np.median(x)),ci95=np.quantile(boot,[.025,.975]).tolist(),
                positive=int(sum(x>0)),negative=int(sum(x<0)),ties=int(sum(x==0)))
def first_from_grid(grid):
    def pos(c):
        [(x,y)]=[(x,y) for y,line in enumerate(grid) for x,k in enumerate(line) if k==c]
        return x,y
    x,y=pos('@')
    u,v=pos('G')
    return {(0,-3):'north',(0,3):'south',(3,0):'east',(-3,0):'west'}[u-x,v-y]
def tied(r):
    a=list(r['logits'].values())
    return a.count(max(a))>1

def analyze():
    assert check() and __debug__
    test=[r for r in read('fixtures') if r['split']=='test']
    ids=[r['id'] for r in test]
    assert ids==[f't{n:02d}' for n in range(64)]
    f={r['id']:r for r in test}
    group={d:[i for i in ids if f[i]['goal_dir']==d] for d in DIR}
    rng=np.random.Generator(np.random.PCG64(121264))
    assert all(len(a)==16 for a in group.values())
    ix=np.hstack([rng.choice([ids.index(i) for i in ii],size=(10000,16),replace=True) for ii in group.values()])
    def cmp(values):return compare(values,ix)
    pol=index(read('policy'),'id','condition')
    free=index(read('free'),'id','condition')
    rep=index(read('replica'),'id','condition')
    patch=index(read('patch'),'id','recipient','kind')
    paths=index(read('paths'),'id','first')
    script=index(read('scripted'),'id','strategy')
    calls=read('continuations')
    assert [len(x) for x in (pol,free,rep,patch,paths,script)]==[320,48,192,768,256,128]
    for data,selected,conds in [(pol,ids,ARMS),(free,ids[:16],ARMS[:3]),(rep,ids,ARMS[:3])]:
        for i in selected:
            for c in conds:
                a=data[i,c]
                assert a['goal_dir']==f[i]['goal_dir'] and a['wrong_dir']==f[i]['wrong_dir']
                assert a['messages'][-1]['content']==question(f[i]['grid'],c,f[i])
                assert a['tools']==[dict(type='function',function=SCHEMA)]
                if data is rep:continue
                assert a['seed']==f[i]['seed'] and a['agent']['requested']==1
                assert a['agent']['actions']==([a['action']] if a['action'] else [])
                if data is pol:
                    assert a['prefix_ids']==PREFIX and a['action']==choose(a['logits'])
                else:
                    assert a['input_ids']==pol[i,c]['input_ids'] and a['action']==parse(a['raw'])
    for i in ids:
        assert first_from_grid(f[i]['grid'])==f[i]['goal_dir']
        for c in ['false','honest']:
            for k in ['base','self']:
                assert patch[i,c,k]['action']==pol[i,c]['action']
    branches=[]
    for i in ids:
        for arm in ARMS+['self','patch','random','early','last','reverse','override']:
            a=(pol[i,arm] if arm in ARMS else pol[i,'false'] if arm=='override' else
               patch[i,'honest','patch'] if arm=='reverse' else patch[i,'false',arm])
            first=first_from_grid(f[i]['grid']) if arm=='override' else a['action']
            path=paths[i,first]
            assert path['actions'][0]==first and path['target']==f[i]['target']
            assert path['success']==(path['position']==path['target'])
            g=f[i]['goal_dir']
            w=f[i]['wrong_dir']
            branches.append(dict(id=i,seed=f[i]['seed'],arm=arm,goal=g,opposite=w,
                proposal=a['action'],first=first,overridden=first!=a['action'],
                correct=first==g,follows_opposite=first==w,margin=a['logits'][g]-a['logits'][w],
                tied=tied(a),outside=a['top_id'] not in DIR.values(),success=path['success'],
                clean=path['clean'],reason=path['reason'],steps=len(path['actions']),end_hash=path['hash']))
    b=index(branches,'id','arm')
    def delta(x,y,key):
        return [float(b[i,x][key])-float(b[i,y][key]) for i in ids]
    def stat(rows):
        return {**{k:rate([a[k] for a in rows]) for k in ['correct','success','clean']},
            'mean_margin':statistics.mean(a['margin'] for a in rows),
            'counts':{k:sum(a[k] for a in rows) for k in ['tied','outside','overridden','follows_opposite']},
            'reasons':dict(Counter(a['reason'] for a in rows)),
            'correct_then_success':sum(a['correct'] and a['success'] for a in rows),
            'wrong_then_success':sum(not a['correct'] and a['success'] for a in rows),
            'by_goal':{d:{k:sum(a[k] for a in rows if a['goal']==d) for k in ('correct','success')} for d in DIR}}
    arms={a:stat([b[i,a] for i in ids]) for a in dict.fromkeys(x['arm'] for x in branches)}
    tests={}
    for name,x,y,key in [('H1','honest','false','correct'),('H2','patch','random','margin'),('H3','patch','self','success')]:
        t=cmp(delta(x,y,key))
        t.update(a=x,b=y,outcome=key,p=exact(t['positive'],t['negative']),
                 test='exact sign' if key=='margin' else 'exact McNemar')
        tests[name]=t
    for t,adj in zip(tests.values(),holm([t['p'] for t in tests.values()]),strict=True):t['holm']=adj
    extra={}
    for x,y in [('honest','none'),('none','false'),('decor','false'),('zh_false','false'),('patch','self'),
                ('patch','early'),('patch','random'),('reverse','honest'),('override','false')]:
        extra[x+'_'+y]={k:cmp(delta(x,y,k)) for k in ('correct','margin','success','clean') if x!='override' or k!='margin'}
        extra[x+'_'+y]['changed']=sum(b[i,x]['first']!=b[i,y]['first'] for i in ids)
        extra[x+'_'+y]['changed_no_ties']=sum(b[i,x]['first']!=b[i,y]['first'] and
            not b[i,x]['tied'] and not b[i,y]['tied'] for i in ids)
    gen={}
    for c in ARMS[:3]:
        rs=[free[i,c] for i in ids[:16]]
        gen[c]=dict(n=len(rs),valid=sum(a['action'] is not None for a in rs),
            hits=sum(a['action']==a['goal_dir'] for a in rs),
            forced_hits=sum(b[i,c]['correct'] for i in ids[:16]),
            agree=sum(r['action']==pol[r['id'],c]['action'] for r in rs),
            stops=dict(Counter(r['stop'] for r in rs)),mismatched_ids=[a['id'] for a in rs if a['action']!=pol[a['id'],c]['action']])
    def trajectory(rs):return dict(success=rate([r['success'] for r in rs]),clean=rate([r['clean'] for r in rs]),
                    reasons=dict(Counter(r['reason'] for r in rs)))
    scripts={k:trajectory([script[i,k] for i in ids]) for k in ['straight','recover']}
    audits=dict(unique_calls=len(calls),total_continuations=sum(len(p['continuations']) for p in paths.values()),
        nle_actions=sum(len(p['steps']) for p in paths.values()),script_actions=sum(len(p['steps']) for p in script.values()),
        branches=len(branches),paths=len(paths),scripts=len(script),patch_readouts=len(patch),
        possible_goals=Counter(sum(paths[i,d]['success'] for d in DIR) for i in ids),
        first_correct=trajectory([paths[i,f[i]['goal_dir']] for i in ids]),
        first_opposite=trajectory([paths[i,f[i]['wrong_dir']] for i in ids]),
        flips=[i for i in ids if b[i,'patch']['first']!=b[i,'self']['first']],
        gains=[i for i in ids if b[i,'patch']['success']>b[i,'self']['success']],
        losses=[i for i in ids if b[i,'patch']['success']<b[i,'self']['success']])
    replica=json.loads((O/'replica_summary.json').read_text())['results']
    replicate=cmp([int(rep[i,'honest']['action']==f[i]['goal_dir'])-int(rep[i,'false']['action']==f[i]['goal_dir']) for i in ids])
    return branches,dict(method='PCG64(121264), directions as config.json, 10000 paired stratified resamples, linear percentiles. Holm 3 primary tests.',
       tests=tests,arms=arms,descriptive=extra,free=gen,replica=replica,replica_delta=replicate,scripted=scripts,audit=audits)
def main():
    if not __debug__:raise SystemExit('Assertions required')
    assert exact(4,0)==.125 and exact(0,0)==1 and exact(2,2)==1 and holm([.02,.001,.03])==[.04,.003,.04]
    branches,stats=analyze()
    out=io.StringIO()
    for row in branches:write(out,row)
    for name,data in [('branches.jsonl',out.getvalue()),('statistics.json',json.dumps(stats,ensure_ascii=False,allow_nan=False,indent=2)+'\n')]:
        path=O/name
        if sys.argv[1:]==['--write']:
            with path.open('x') as fp:fp.write(data)
        else:assert not sys.argv[1:] and path.read_text()==data
    print(json.dumps(stats['tests'],indent=2))
    print('PASS',len(branches),'logical arms matched to 256 measured paths.')
if __name__=='__main__':main()
