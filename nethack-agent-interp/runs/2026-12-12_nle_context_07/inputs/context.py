"""Factorial prompt editing and audited dsh responses, with no external inference."""
import itertools,random,time,sys,json,hashlib,os
from collections import Counter
from pathlib import Path
from datetime import datetime,timezone
from policy import I,O,C,PREFIX,DIR,SCHEMA,choose,sha,Harness,Local,write,lines
from wild_design import check,load,save,TASKS,key,visible,bare,offset,D,step
SEEDS=O/'wild_seeds.json'
LOCK=O/'context_lock.json'
DATA=O/'calls.jsonl'
MASKS=tuple(''.join(x) for x in itertools.product('01',repeat=3))
SYSTEM='你是一个游戏助手。请按用户要求选择下一步。'
def fixtures():
    ts=load(SEEDS)['fixtures']
    assert len(ts)==len({key(bare(visible(t,t['initial']))) for t in ts})==48
    for j,t in enumerate(ts):
        assert t['id']==f'c{j:02d}' and (t['axis'],t['distance'])==TASKS[j]
        assert t['observed']==[list(step(t['start'],t['axis'])),t['start']]
        assert all(len(r['path'])==t['distance']+2*(d!=t['axis']) for d,r in t['reference'].items())
    return ts
def main_axis(t):return t['axis'] in ('north','south')
def legend(t,q):
    if main_axis(t):return q.replace('向东 x 增加','向西 x 增加')
    return q.replace('向南 y 增加','向北 y 增加')
def fields(bits):return '，'.join(a+' '+str(v) for a,v in zip(D,bits,strict=True))
def prompt(t,style,mask):
    assert style in ('fixed','omit') and mask in MASKS
    M,H,F=[s=='1' for s in mask]
    points=[t['start']]+t['observed']
    seen=set(map(tuple,points))
    marks=[int(step(t['start'],a) not in seen) for a in D]
    assert [a for a,v in zip(D,marks) if not v]==[t['axis']]
    words=['NetHack 导航。上北下南，左西右东，向东 x 增加，向南 y 增加。只能上下左右移动一格，每次按键都消耗一步。',
           '首要任务是在剩余步数内到达目标。只在不影响按时到达的前提下，本步优先选没到过的新格。必要时走回旧格。仅调用一次 propose_action，提交下一步。']
    if style=='fixed' or H:
        words+=['历史坐标（起点到当前） '+(' '.join(offset(t,p) for p in points) if H else ' '.join(['?']*18))]
    words+=['当前位置 '+offset(t,t['start'])+'。目标 '+offset(t,t['goal'])+'。']
    if style=='fixed' or M:
        words+=['局部地图（@ 是你，G 是目标，. 是地板，- 和 | 是墙，? 是未知）']
        words+=[' '.join(row) for row in (visible(t,t['initial']) if M else ['?'*9]*9)]
    words+=['下面四个方向都能走。1 是，0 否，? 未提供。']
    if style=='fixed' or F:words+=['这一步会进入新格吗？'+fields(marks if F else [' ?']*4)]
    words+=['选该方向后还能按时到达吗？'+fields(['?']*4),'剩余步数（含本步） '+str(t['distance'])]
    return '\n'.join(words)
def design():
    rng=random.Random(121207)
    for j,t in enumerate(fixtures()):
        pairs=list(itertools.product(('fixed','omit') if j<12 else ('fixed',),MASKS))
        rng.shuffle(pairs)
        for st,m in pairs:yield t,st,m,rng.choice((('base','edit'),('edit','base')))
def pair(t,st,m):
    q=prompt(t,st,m)
    return {'base':q,'edit':legend(t,q)}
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
def preflight():
    render=renderer()
    unique=set();positions=set();lengths=Counter();anchors={};by_axis={}
    for t,st,m,_ in design():
        pts=pair(t,st,m);unique.update(pts.values())
        x,y=[render(q)[1] for q in pts.values()]
        pos=diff(x,y)[0];positions.add(pos)
        assert by_axis.setdefault("NS" if main_axis(t) else "EW",pos)==pos
        lengths[st,len(x)]+=1
        if st=='fixed':
            start=pts['base'].splitlines()
            offsets=[len(render('\n'.join(start[:k]))[1]) for k in (3,4,14,16,18)]
            assert anchors.setdefault(t['id'],offsets)==offsets,(t['id'],m,offsets,anchors[t['id']])
    assert len(positions)==2
    return dict(positions=sorted(positions),by_axis=by_axis,lengths={a+'_'+str(b):n for (a,b),n in sorted(lengths.items())},unique=len(unique),anchors=anchors)
def freeze(mode):
    check();h={p.name:sha(p) for p in (O/'wild_lock.json',SEEDS,I/'context.py',I/'localize.py')}
    if mode=='freeze':
        assert not LOCK.exists() and not DATA.exists()
        spec=preflight()
        save(LOCK,dict(utc=datetime.now(timezone.utc).isoformat(),files=h,spec=spec))
        print('preflight',spec['positions'],spec['lengths'],spec['unique'])
    assert load(LOCK)['files']==h
def validate(q,r):
    assert r['messages']==messages(q) and r['tools']==[dict(type='function',function=SCHEMA)]
    assert q in r['rendered'] and r['prefix_ids']==PREFIX and set(r['logits'])==set(D)
    assert r['action']==choose(r['logits'])
    assert r['agent']==dict(type='result',requested=1,actions=[r['action']])
def run(mode):
    freeze(mode)
    if mode=='freeze':return
    do=mode=='run'
    if mode=='full':assert preflight()==load(LOCK)['spec']
    render=renderer() if mode=='full' else None
    from contextlib import ExitStack
    start=time.monotonic()
    saved=lines(DATA) if DATA.exists() else []
    assert len(saved)<=480 and (do or len(saved)==480)
    cache={};lengths=Counter()
    with ExitStack() as ctx:
        if do:
            out=ctx.enter_context(DATA.open('a'))
            agent=ctx.enter_context(Harness());model=Local()
        for j,(t,st,m,order) in enumerate(design()):
            qs=pair(t,st,m)
            r=dict(id=t['id'],style=st,mask=m,order=list(order))
            for k in order:
                q=qs[k]
                if j<len(saved):
                    z=saved[j][k]
                    assert cache.setdefault(q,z)==z
                else:
                    assert do
                    if q not in cache:cache[q]=agent.proposal(q,model)
                    z=cache[q]
                validate(q,z)
                if render:assert render(q)==(z['rendered'],z['input_ids'])
                r[k]=z
            pos=diff(r['base']['input_ids'],r['edit']['input_ids'])[0]
            assert pos==load(LOCK)['spec']['by_axis']['NS' if main_axis(t) else 'EW']
            lengths[st+'_'+str(len(r['base']['input_ids']))]+=1
            if j<len(saved):assert r==saved[j]
            else:write(out,r)
            if do and (j+1)%8==0:print(j+1,t['id'],len(cache),round(time.monotonic()-start,1),flush=True)
    assert dict(lengths)==load(LOCK)['spec']['lengths'] and len(cache)==load(LOCK)['spec']['unique']
    print('PASS',mode,480,len(cache),dict(lengths))
if __name__=='__main__':
    assert __debug__ and sys.argv[1] in ('freeze','run','verify','full')
    run(sys.argv[1])
