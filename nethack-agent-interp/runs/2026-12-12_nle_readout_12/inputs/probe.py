"""Counterbalanced readout requests, with no external inference."""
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
ARMS=tuple(D)+('neutral',)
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
from wild_design import UPSTREAM,CLOCKWISE
CLAUSE=dict(north='向北 y 减少。',east='向东 x 增加。',south='向南 y 增加。',west='向西 x 减少。',neutral='本局游戏开始。')
F=O/'calls.jsonl'
def design():
    jobs=[]
    for i,t in enumerate(load(MAP)['fixtures']):
        assert t['id']==f'u{i:02d}' and t['targets']['B']['axis']==CLOCKWISE[t['axis']]
        for prefix,label,arm in itertools.product('os','AB',ARMS):
            u=t if prefix=='o' else dict(t,targets=dict(A=t['targets']['B'],B=t['targets']['A']))
            g=layout(u).translate(str.maketrans('AB','CD'))
            target='目的地为 '+dict(A='C',B='D')[label]+'。'
            clause=CLAUSE[arm]
            rule=target+clause if t['first']=='target' else clause+target
            q='\n'.join(['请读下面的 NetHack 地图。上方为北，右方为东。','@ 表示当前位置，C 和 D 表示两个地点，. 可以通过，- 与 | 是墙，? 未知。',g,
                rule,'还有两步。每步只走一格，不能斜走。请选择能按时到达目的地的第一步，只调用一次 propose_action。'])
            jobs.append((dict(id=t['id'],key=prefix+label,arm=arm,goal=u['targets'][label]['axis']),q))
    assert len({q for meta,q in jobs})==len(jobs)==480
    random.Random(121212).shuffle(jobs);return jobs
def decode(current,other=None,order=None):
    # No task metadata, map, candidate axis or target is supplied here.
    s={d:current[d]-(other[d] if other is not None else 0) for d in DIR}
    return max(order or sorted(DIR,key=DIR.get),key=s.get)
def stage(mode):
    check();jobs=design()
    h={p.name:sha(p) for p in (I/'probe.py',I/'plan.md',I/'policy.py',I/'dsh.mjs',I/'config.json',MAP,O/'wild_lock.json',O/'contrast_map_lock.json')}
    if mode=='freeze':assert not LOCK.exists() and not F.exists()
    else:assert load(LOCK)['files']==h
    old=lines(F) if F.exists() else []
    assert len(old)<=480 and (mode in ('run','freeze') or len(old)==480)
    render=renderer() if mode in ('freeze','full') else None
    ids={};hashes=[];targets=Counter()
    with ExitStack() as stack:
        if mode=='run' and len(old)<480:
            agent=stack.enter_context(Harness());model=Local();out=stack.enter_context(F.open('a'))
        for j,(obj,q) in enumerate(jobs):
            if mode=='freeze':s,x=render(q)
            else:
                z=old[j]['receipt'] if j<len(old) else agent.proposal(q,model)
                validate(q,z);s,x=z['rendered'],z['input_ids']
                if render:assert render(q)==(s,x)
                row=dict(**obj,receipt=z)
                if j<len(old):assert row==old[j]
                else:
                    write(out,row)
                    if (j+1)%16==0:print(datetime.now(timezone.utc).isoformat(),j+1,flush=True)
            assert len(x)==483
            hashes.append(key([obj,q,s,x]))
            ids[obj['id'],obj['key'],obj['arm']]=x
    for (tid,k,a),x in ids.items():
        p=diff(ids[tid,k[0]+'A',a],ids[tid,k[0]+'B',a])[0]
        assert p in (440,445) and p==diff(ids[tid,k[0]+'A','neutral'],ids[tid,k[0]+'B','neutral'])[0]
        assert sum(u!=v for u,v in zip(ids[tid,'s'+k[1],a],ids[tid,'o'+k[1],a],strict=True))==2
        targets[p]+=1
    assert targets==Counter({440:240,445:240})
    if mode=='freeze':save(LOCK,dict(files=h,requests=hashes,utc=datetime.now(timezone.utc).isoformat()))
    assert load(LOCK)['requests']==hashes
    print('PASS',mode,len(ids),targets)
if __name__=='__main__':
    assert __debug__ and sys.argv[1] in ('freeze','run','verify','full')
    stage(sys.argv[1])
