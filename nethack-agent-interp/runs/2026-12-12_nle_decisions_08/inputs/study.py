"""Factorial prompt editing and audited dsh responses, with no external inference."""
import itertools,random,time,sys,json,hashlib,os
from collections import Counter
from pathlib import Path
from datetime import datetime,timezone
from policy import I,O,C,PREFIX,DIR,SCHEMA,choose,sha,Harness,Local,write,lines
from wild_design import check,load,save,TASKS,key,visible,bare,offset,D,step
SEEDS=O/'wild_seeds.json'
LOCK=O/'study_lock.json'
DATA=O/'choices.jsonl'
STYLES=('dual','route')
ORDERS=('xy','yx')
ARMS=('base','edit','same')
SYSTEM='你是一个游戏助手。请按用户要求选择下一步。'
def fixtures():
    ts=load(SEEDS)['fixtures']
    assert len(ts)==len({key(bare(visible(t,t['initial']))) for t in ts})==48
    for j,t in enumerate(ts):
        assert t['id']==f's{j:02d}' and (t['axis'],t['distance'])==TASKS[j]
        assert t['observed']==[list(step(t['start'],t['axis'])),t['start']]
        assert all(len(r['path'])==t['distance']+2*(d!=t['axis']) for d,r in t['reference'].items())
    return ts
def main_axis(t):return t['axis'] in ('north','south')

def fields(bits):return '，'.join(a+' '+str(v) for a,v in zip(D,bits,strict=True))
def prompt(t,style,order,arm):
    assert style in STYLES and order in ORDERS and arm in ARMS
    points=[t['start']]+t['observed']
    seen=set(map(tuple,points))
    marks=[int(step(t['start'],a) not in seen) for a in D]
    assert [a for a,v in zip(D,marks) if not v]==[t['axis']]
    legend=dict(x='向东 x 增加',y='向南 y 增加')
    if arm!='base':
        a='x' if main_axis(t) else 'y'
        assert all((p[0] if a=='x' else p[1])==(t['start'][0] if a=='x' else t['start'][1]) for p in points+[t['goal']])
        legend[a]=('向西 x ' if a=='x' else '向北 y ')+('增加' if arm=='edit' else '减少')
    instr='首要任务是在剩余步数内到达目标。'
    if style=='dual':instr+='只在不影响按时到达的前提下，本步优先选没到过的新格。必要时走回旧格。'
    instr+='仅调用一次 propose_action，提交下一步。'
    words=['NetHack 导航。上北下南，左西右东，'+'，'.join(legend[k] for k in order)+'。只能上下左右移动一格，每次按键都消耗一步。',instr,
        '历史坐标（起点到当前） '+' '.join(offset(t,p) for p in points),
        '当前位置 '+offset(t,t['start'])+'。目标 '+offset(t,t['goal'])+'。',
        '局部地图（@ 是你，G 是目标，. 是地板，- 和 | 是墙，? 是未知）',
        *[' '.join(row) for row in visible(t,t['initial'])],
        '下面四个方向都能走。1 是，0 否，? 未提供。',
        '这一步会进入新格吗？'+fields(marks),
        '选该方向后还能按时到达吗？'+fields(['?']*4),'剩余步数（含本步） '+str(t['distance'])]
    return chr(10).join(words)
def design():
    rng=random.Random(121208)
    for t in fixtures():
        tests=list(itertools.product(STYLES,ORDERS))
        rng.shuffle(tests)
        for st,order in tests:yield t,st,order,rng.sample(ARMS,3)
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
def check_ids(t,order,ids):
    p=314 if (order=='xy')==main_axis(t) else 319
    assert diff(ids['base'],ids['edit'])[0]==p
    assert diff(ids['edit'],ids['same'])[0]==p+3
    return p
def inspect_inputs():
    render=renderer()
    seen=set();lengths=Counter();positions=Counter();digest=[]
    for t,st,order,sequence in design():
        batch={}
        for arm in sequence:
            q=prompt(t,st,order,arm)
            seen.add(q)
            s,ids=render(q)
            batch[arm]=ids
            lengths[st+'_'+str(len(ids))]+=1
            digest.append(key([q,s,ids]))
        positions[str(check_ids(t,order,batch))]+=1
    assert len(seen)==576 and len(lengths)==2 and lengths['dual_623']==288
    return dict(count=len(seen),lengths=dict(lengths),positions=dict(positions),digest=key(digest))
def lock(mode):
    check()
    files={p.name:sha(p) for p in (I/'study.py',SEEDS,O/'wild_lock.json')}
    if mode=='freeze':
        assert not DATA.exists() and not LOCK.exists()
        spec=inspect_inputs()
        save(LOCK,dict(files=files,spec=spec,utc=datetime.now(timezone.utc).isoformat()))
        print('PASS preflight',spec)
    assert files==load(LOCK)['files']
def run(mode):
    lock(mode)
    if mode=='freeze':return
    from contextlib import ExitStack
    go=mode=='run';start=time.monotonic()
    saved=lines(DATA) if DATA.exists() else []
    assert len(saved)<=192 and (go or len(saved)==192)
    render=renderer() if mode=='full' else None
    lengths=Counter();positions=Counter();seen=set();digest=[]
    with ExitStack() as ctx:
        if go and len(saved)<192:
            out=ctx.enter_context(DATA.open('a'))
            agent=ctx.enter_context(Harness());model=Local()
        for j,(t,st,order,seq) in enumerate(design()):
            header=dict(id=t['id'],style=st,order=order,sequence=seq)
            r=header.copy()
            for arm in seq:
                q=prompt(t,st,order,arm)
                z=saved[j][arm] if j<len(saved) else agent.proposal(q,model)
                validate(q,z)
                if render:assert render(q)==(z['rendered'],z['input_ids'])
                seen.add(q)
                lengths[st+'_'+str(len(z['input_ids']))]+=1
                digest.append(key([q,z['rendered'],z['input_ids']]))
                r[arm]=z
            positions[str(check_ids(t,order,{a:r[a]['input_ids'] for a in seq}))]+=1
            if j<len(saved):assert saved[j]==r
            else:write(out,r)
            if go and (j+1)%4==0:print(t['id'],3*(j+1),round(time.monotonic()-start,2),flush=True)
    assert load(LOCK)['spec']==dict(count=len(seen),lengths=dict(lengths),positions=dict(positions),digest=key(digest))
    print('PASS',mode,len(seen),dict(lengths),dict(positions))
if __name__=='__main__':
    assert __debug__ and sys.argv[1] in ('freeze','run','verify','full')
    run(sys.argv[1])
