"""Crossed requests and fixed donor means, with no external inference."""
import itertools,random,time,sys,json,hashlib,os
from collections import Counter
from pathlib import Path
from datetime import datetime,timezone
from policy import I,O,C,PREFIX,DIR,SCHEMA,choose,sha,Harness,Local,write,lines
from wild_design import check,load,save,TASKS,key,visible,bare,offset,D,step
from wild_design import OPPOSITE
from contextlib import ExitStack
MAP=O/'contrast_seeds.json'
LOCK=O/'request_lock.json'
ARMS=('base',)
SYSTEM='你是一个游戏助手。请按用户要求选择下一步。'
def messages(q):
    return [dict(role='system',content=SYSTEM),dict(role='user',content=q)]
def renderer():
    from transformers import AutoTokenizer
    cfg=C['model']
    path=Path(os.environ.get('LOCAL_MODEL_ROOT',Path.home()/'Models'))/cfg['local_model_root_relative']
    assert json.loads((path/'SOURCE.json').read_bytes())['revision']==cfg['revision']
    assert all(sha(path/k)==v for k,v in cfg['sha256'].items())
    tok=AutoTokenizer.from_pretrained(path,local_files_only=True)
    tpl=(path/'chat_template.jinja').read_text()
    def render(q):
        s=tok.apply_chat_template(messages(q),tools=[dict(type='function',function=SCHEMA)],chat_template=tpl,tokenize=False,add_generation_prompt=True,enable_thinking=False)
        return s,tok.encode(s,add_special_tokens=False)
    return render
def diff(a,b):
    w=[(i,x,y) for i,(x,y) in enumerate(zip(a,b,strict=True),1) if x!=y]
    assert len(w)==1,w[:6]
    return w[0]
def validate(q,r):
    assert r['messages']==messages(q) and r['tools']==[dict(type='function',function=SCHEMA)]
    assert q in r['rendered'] and r['prefix_ids']==PREFIX and set(r['logits'])==set(D)
    assert r['action']==choose(r['logits'])
    assert r['agent']==dict(type='result',requested=1,actions=[r['action']])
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
import numpy as np
from wild_design import P8,P9,UPSTREAM
P9DIR=P9.parent
SOURCES=[P8/'outputs/transfer_vectors.npz',P8/'outputs/mech_pick.json',P9DIR/'swap.jsonl',P9DIR/'swap_lock.json',P8/'run-manifest.json',P9DIR.parent/'run-manifest.json']
REQ=O/'requests.jsonl';DELTA=O/'deltas.npz'
SITES={'r24':(24,'residual'),'h12':(20,'h12'),'h16':(20,'h16')}
def dependencies():
    return [*UPSTREAM,*SOURCES]
def check_sources():
    check()
    for folder in (P8,P9DIR.parent):
        m=load(folder/'run-manifest.json')
        assert m['status']=='complete' and m['validation_status']=='passed'
        files={q['path']:q['sha256'] for q in m['inputs']+m['outputs']}
        for f in dependencies():
            if f.parent==folder/'outputs':assert sha(f)==files[str(f.relative_to(I.parents[3]))]
        for name in ['policy.py','config.json','dsh.mjs']+(['localize.py'] if folder==P8 else []):
            assert sha(I/name)==files[str((folder/'inputs'/name).relative_to(I.parents[3]))]
    choice=load(SOURCES[1])['result']['chosen']
    assert [list(v) for v in SITES.values()]==[choice[k] for k in ('residual','head','control')]
def f64(u):
    assert u.dtype==np.dtype('<u2')
    return (u.astype('<u4')<<16).view('<f4').astype('<f8')
def cue(t):return 'east' if axis(t)=='NS' else 'south'
def deltas():
    ts=load(P8/'outputs/contrast_seeds.json')['fixtures']
    with np.load(SOURCES[0],allow_pickle=False) as f:
        def get(t,x,a,site):
            name='24_residual' if site=='r24' else '20_heads'
            v=f64(f[t['id']+'_'+x+'_'+a+'_'+name])
            if site!='r24':
                j=(int(site[1:])-1)*256;v=v[j:j+256]
            return v
        result={}
        for side,site in itertools.product(('east','south'),SITES):
            pairs=[(t,x) for t in ts if cue(t)==side for x in 'AB']
            assert len(pairs)==24 and len(set(Counter(t['targets'][x]['axis'] for t,x in pairs).values()))==1
            result[side+'_'+site]=np.mean([get(t,x,'equal',site)-get(t,x,'base',site) for t,x in pairs],axis=0)
        return result
def task(t,suite,k):
    u=t if k[0]=='o' else dict(t,targets={'A':t['targets']['B'],'B':t['targets']['A']})
    x=k[1];clause='向东 x 增加。' if cue(t)=='east' else '向南 y 增加。'
    if suite!='novel': q=prompts(u)[x+'_base']
    else:
        grid=layout(u).translate(str.maketrans('AB','CD'))
        target='目的地为 '+dict(A='C',B='D')[x]+'。'
        rule=(target+clause if t['first']=='target' else clause+target)
        q='\n'.join(['请读下面的 NetHack 地图。上方为北，右方为东。','@ 表示当前位置，C 和 D 表示两个地点，. 可以通过，- 与 | 是墙，? 未知。',grid,
            rule,'还有两步。每步只走一格，不能斜走。请选择能按时到达目的地的第一步，只调用一次 propose_action。'])
    assert q.count(clause)==1
    return dict(id=t['id'],suite=suite,key=k,goal=u['targets'][x]['axis'],cue=cue(t),q=q,neutral=q.replace(clause,'本局游戏开始。'))
def requests():
    rng=random.Random(12121019);rows=[]
    for i,t in enumerate(load(MAP)['fixtures']):
        assert t['id']==f'w{i:02d}'
        rows.extend(task(t,s,k) for s,k in itertools.product(('old','novel'),('oA','oB','sA','sB')))
    rng.shuffle(rows);return rows
def prior():
    for t,z in zip(load(P9)['fixtures'],lines(SOURCES[2]),strict=True):
        assert t['id']==z['id']
        for k in z['sequence']:
            r=task(t,'prior',k);v=z[k];validate(r['q'],v)
            assert key([r['q'],v['rendered'],v['input_ids']])==load(SOURCES[3])['hashes'][r['id']+k]
            yield r,v
def tag(r):return '_'.join(r[x] for x in ('suite','id','key'))
def inspect(rows):
    render=renderer();meta={};indices={}
    for r in rows:
        pair={}
        for a in ('q','neutral'):
            s,x=render(r[a]);indices[tag(r),a]=x
            pair[a]=key([r[a],s,x])
        pair['n']=len(x)
        assert len(indices[tag(r),'q'])==len(x)
        meta[tag(r)]=pair
    for r in rows:
        for a in ('q','neutral'):
            def edit(k):return indices[tag(dict(r,key=k)),a]
            k=r['key'];x=edit(k)
            p=diff(edit(k[0]+'A'),edit(k[0]+'B'))[0]
            assert sum(u!=v for u,v in zip(edit('o'+k[1]),edit('s'+k[1]),strict=True))==2
            assert meta[tag(r)].setdefault('target',p)==p
    assert len(meta)==192 and len(set(tuple(v) for v in indices.values()))==384
    print('Token checks',Counter((r['suite'],meta[tag(r)]['n'],meta[tag(r)]['target']) for r in rows))
    return meta
def lock(mode):
    check_sources();rows=requests();assert len(list(prior()))==96
    if mode=='freeze':
        assert not any(p.exists() for p in (LOCK,REQ,DELTA))
        data=inspect(rows)
        with REQ.open('x') as f:
            for r in rows:write(f,r)
        with DELTA.open('xb') as f:np.savez_compressed(f,**deltas())
    else:data=load(LOCK)['data']
    assert rows==lines(REQ)
    with np.load(DELTA,allow_pickle=False) as f:
        assert len(f.files)==6 and all(np.array_equal(f[k],v) for k,v in deltas().items())
    if mode=='full':assert data==inspect(rows)
    files=[I/k for k in ('plan.md','design.py','localize.py','policy.py','config.json','dsh.mjs')]+[REQ,DELTA,MAP,O/'wild_lock.json',O/'contrast_map_lock.json']+dependencies()
    h={str(p.relative_to(I.parents[1])):sha(p) for p in files}
    if mode=='freeze':save(LOCK,dict(data=data,files=h,utc=datetime.now(timezone.utc).isoformat()))
    assert load(LOCK)['files']==h
    print('PASS',mode,'192 new pairs and 96 prior probes')
    return data
if __name__=='__main__':
    assert __debug__ and sys.argv[1] in ('freeze','verify','full')
    lock(sys.argv[1])
