"""Mirrored target positive-control experiment. All inference through isolated local dsh."""
import itertools,json,random,sys,time,math
from statistics import mean
from collections import Counter
from datetime import datetime,timezone
from contextlib import ExitStack
from study import I,O,lines,save,load,key,sha,renderer,validate,Local,Harness,write,diff,D,DIR,ARMS,visible,check
from wild_design import OPPOSITE
MAP=O/'contrast_seeds.json';LOCK=O/'contrast_lock.json';RAW=O/'contrast_calls.jsonl';SUMMARY=O/'contrast.json'
def axis(t):return 'NS' if t['axis'] in ('north','south') else 'EW'
def layout(t):
    rows=list(map(list,visible(dict(t,goal=[-1,-1]),t['initial'])))
    for label in ('A','B'):
        end=t['targets'][label]
        x,y=[a-b+4 for a,b in zip(end['goal'],t['start'])]
        assert rows[y][x]=='.'
        rows[y][x]=label
        for a,b in end['refs'].items():
            assert b['positions'][-1]==end['goal'] and len(b['path'])==2+2*int(a!=end['axis'])
    return '\n'.join(' '.join(row) for row in rows)
def prompts(t):
    body=layout(t)
    out={}
    for label,arm in itertools.product(('A','B'),ARMS):
        spec=('向东 x 增加' if arm=='base' else '向西 x 增加') if axis(t)=='NS' else ('向南 y 增加' if arm=='base' else '向北 y 增加')
        if arm=='same':spec=spec.replace('增加','减少')
        terms=dict(legend=spec+'。',target='本轮目标是 '+label+'。')
        seq=[t['first'],'target' if t['first']=='legend' else 'legend']
        out[label+'_'+arm]='\n'.join(['NetHack 导航。上北下南，左西右东。',''.join(terms[k] for k in seq),
            '@ 是你。A 和 B 是两个不同的地点，. 是地板，- 和 | 是墙，? 是未知。',body,
            '剩余两步，只能上下左右移动一格。请沿最短路线走向本轮目标。只调用一次 propose_action，提交下一步。'])
    return out
def design():
    ts=load(MAP)['fixtures'];assert len(ts)==24
    rng=random.Random(12120815)
    for j,t in enumerate(ts):
        assert t['id']==f'm{j:02d}' and t['targets']['B']['axis']==OPPOSITE[t['axis']]
        d=prompts(t)
        yield t,d,rng.sample(list(d),6)
def analyze_ids(t,ids):
    target=[diff(ids['A_'+a],ids['B_'+a])[0] for a in ARMS]
    word=[diff(ids[x+'_base'],ids[x+'_edit'])[0] for x in 'AB']
    sign=[diff(ids[x+'_edit'],ids[x+'_same'])[0] for x in 'AB']
    assert len(set(target))==len(set(word))==len(set(sign))==1
    assert (word[0]<target[0])==(t['first']=='legend') and sign[0]==word[0]+3
    return [len(ids['A_base']),target[0],word[0],sign[0]]
def acquire(mode):
    check()
    h={p.name:sha(p) for p in [MAP,I/'contrast_plan.md',I/'contrast.py',O/'contrast_map_lock.json',O/'study_lock.json',I/'study.py']}
    render=renderer() if mode in ('freeze','full') else None
    go=mode=='run'
    if mode=='freeze':assert not RAW.exists() and not LOCK.exists()
    else:assert load(LOCK)['files']==h
    old=lines(RAW) if RAW.exists() else []
    assert len(old)<=24 and (go or mode=='freeze' or len(old)==24)
    seen=set();spec={};outids=[]
    with ExitStack() as ctx:
        if go and len(old)<24:
            agent=ctx.enter_context(Harness());model=Local()
            out=ctx.enter_context(RAW.open('a'))
        for j,(t,d,seq) in enumerate(design()):
            ids={};r=dict(id=t['id'],sequence=seq)
            for k in seq:
                q=d[k];seen.add(q)
                if mode=='freeze':s,x=render(q)
                else:
                    z=old[j][k] if j<len(old) else agent.proposal(q,model)
                    validate(q,z)
                    s,x=z['rendered'],z['input_ids']
                    if render:assert render(q)==(s,x)
                    r[k]=z
                ids[k]=x;outids.append(key([q,s,x]))
            spec[t['id']]=analyze_ids(t,ids)
            if j<len(old):assert r==old[j]
            elif go:write(out,r);print(j,flush=True)
    assert len(seen)==144
    rec=dict(spec=spec,digest=key(outids),files=h)
    if mode=='freeze':save(LOCK,dict(data=rec,files=h,utc=datetime.now(timezone.utc).isoformat()))
    assert load(LOCK)['data']==rec
    print('PASS contrast',mode,Counter(map(tuple,spec.values())))
def edge(t,z,w):
    a,b=z['logits'],w['logits'];x=t['axis'];y=OPPOSITE[x]
    v=[b[d]-a[d] for d in D]
    return dict(switch=int(z['action']!=w['action']),axis_abs=abs((b[x]-b[y])-(a[x]-a[y])),
                rms=math.sqrt(mean((u-mean(v))**2 for u in v)))
def avg(edges):
    return {k:mean(v[k] for v in edges) for k in edges[0]}
def tie(z):
    v=list(z['logits'].values())
    return v.count(max(v))>1
def detail(t,r,arm):
    names=['A_base','B_base','A_'+arm,'B_'+arm]
    def success(k):return r[k]['action']==t['targets'][k[0]]['axis']
    target=avg([edge(t,r[u],r[v]) for u,v in [names[:2],names[2:]]])
    cue=avg([edge(t,r[u],r[v]) for u,v in zip(names[:2],names[2:])])
    return dict(id=t['id'],axis=axis(t),first=t['first'],target=target,cue=cue,delta={k:cue[k]-target[k] for k in cue},
          tie=any(tie(r[k]) for k in names),actions=[r[k]['action'] for k in names],ok=list(map(success,names)))
def exact(ds):
    v=Counter({0:1})
    for a in ds:
        n=round(2*a)
        assert n==2*a
        v2=Counter()
        for x,k in v.items():v2[x+n]+=k;v2[x-n]+=k
        v=v2
    return sum(c for x,c in v.items() if abs(x)>=2*abs(sum(ds)))/2**len(ds)
def summarize(items):
    n=len(items)
    if n==0:return dict(n=0)
    ds=[z['delta']['switch'] for z in items]
    pairs=[(q['ok'][j],q['ok'][j+2]) for q in items for j in (0,1)]
    return dict(n=n,tied=sum(q['tie'] for q in items),by_type={k:avg([q[k] for q in items]) for k in ('target','cue','delta')},
        higher=sum(d>0 for d in ds),lower=sum(d<0 for d in ds),equal=ds.count(0),two_sided=exact(ds),
        both_base=sum(all(q['ok'][:2]) for q in items),both_alt=sum(all(q['ok'][2:]) for q in items),
        ok_base=sum(a for a,b in pairs),ok_alt=sum(b for a,b in pairs),lost=sum(a and not b for a,b in pairs),
        regained=sum(b and not a for a,b in pairs))
def report():
    data=lines(RAW)
    result=dict(hashes={p.name:sha(p) for p in (RAW,LOCK)})
    for arm in ['edit','same']:
        detail_rows=[detail(t,r,arm) for (t,_,_),r in zip(design(),data,strict=True)]
        groups={'all':detail_rows,'untied':[r for r in detail_rows if not r['tie']]}
        groups.update({v:[q for q in detail_rows if q[k]==v] for k,vals in (('axis',('NS','EW')),('first',('target','legend'))) for v in vals})
        result[arm]=dict(groups={k:summarize(v) for k,v in groups.items()},rows=detail_rows)
    return result
if __name__=='__main__':
    mode=sys.argv[1]
    assert __debug__ and mode in ('freeze','run','create','verify','full')
    acquire(mode)
    if mode in ('create','verify','full'):
        v=report()
        if mode=='create':save(SUMMARY,v)
        assert load(SUMMARY)==v
        print('PASS mirrored summaries')
