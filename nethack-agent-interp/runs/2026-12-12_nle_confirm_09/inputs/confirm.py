"""Factorial prompt editing and audited dsh responses, with no external inference."""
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
ARMS=('base','edit','same')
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
def analyze_ids(t,ids):
    target=[diff(ids['A_'+a],ids['B_'+a])[0] for a in ARMS]
    word=[diff(ids[x+'_base'],ids[x+'_edit'])[0] for x in 'AB']
    sign=[diff(ids[x+'_edit'],ids[x+'_same'])[0] for x in 'AB']
    assert len(set(target))==len(set(word))==len(set(sign))==1
    assert (word[0]<target[0])==(t['first']=='legend') and sign[0]==word[0]+3
    return [len(ids['A_base']),target[0],word[0],sign[0]]
PLAIN=['游戏已经开始。','游戏回合开始。','现在游戏开始。','当前游戏进行中。','这是游戏画面。','游戏正在进行。','本局已经开始。','本局正在进行。','本局游戏开始。','现在开始游戏。']
def replace(t,d,x,v):
    clause='向东 x 增加。' if axis(t)=='NS' else '向南 y 增加。'
    assert d[x+'_base'].count(clause)==1
    return d[x+'_base'].replace(clause,v)
def design(ts,plain):
    rng=random.Random(121209)
    for extra in [False,True]:
        for j,t in enumerate(ts):
            assert t['id']==f'v{j:02d}' and t['targets']['B']['axis']==OPPOSITE[t['axis']]
            d=prompts(t)
            if extra:d={x+'_plain':replace(t,d,x,plain) for x in 'AB'}
            else:d.update({x+'_'+k:replace(t,d,x,v) for x in 'AB' for k,v in [('drop',''),('equal','地点用字母标记。')]})
            seq=list(d);rng.shuffle(seq)
            yield 'plain' if extra else 'calls',j,t,d,seq
def acquire(mode):
    assert mode in ('freeze','run','verify','full') and __debug__
    check()
    files={p.name:sha(p) for p in (I/'confirm.py',O/'wild_lock.json',O/'contrast_map_lock.json',MAP)}
    ts=load(MAP)['fixtures'];assert len(ts)==24
    render=renderer() if mode in ('freeze','full') else None
    paths={k:O/(k+'.jsonl') for k in ('calls','plain')}
    if mode=='freeze':
        assert not LOCK.exists() and not any(p.exists() for p in paths.values())
    else:assert load(LOCK)['files']==files
    if render:
        lengths={v:len(render(replace(ts[0],prompts(ts[0]),'A',v))[1]) for v in PLAIN}
        print(lengths,flush=True)
        plain=next(v for v,n in lengths.items() if n==481)
    else:
        lengths=load(LOCK)['lengths'];plain=load(LOCK)['plain']
    old={k:(lines(p) if p.exists() else []) for k,p in paths.items()}
    assert all(len(x)<=24 and (mode in ('freeze','run') or len(x)==24) for x in old.values())
    seen=set();digests={};spec={}
    with ExitStack() as ctx:
        if mode=='run' and any(len(x)<24 for x in old.values()):
            agent=ctx.enter_context(Harness());model=Local()
            dest={k:ctx.enter_context(p.open('a')) for k,p in paths.items()}
        for batch,j,t,qs,seq in design(ts,plain):
            tid=t['id'];row=dict(id=tid,sequence=seq);ids={};prev=old[batch]
            for k in seq:
                q=qs[k];assert q not in seen;seen.add(q)
                if mode=='freeze':s,x=render(q)
                else:
                    z=prev[j][k] if j<len(prev) else agent.proposal(q,model)
                    validate(q,z);s,x=z['rendered'],z['input_ids']
                    if render:assert render(q)==(s,x)
                    row[k]=z
                assert len(x)==(476 if k.endswith('_drop') else 481)
                ids[k]=x
                name=tid+'_'+k;digests[name]=key([q,s,x])
                if mode!='freeze':assert digests[name]==load(LOCK)['hashes'][name]
            if batch=='calls':
                spec[tid]=analyze_ids(t,ids)
                assert spec[tid]==([481,317,319,322] if t['first']=='target' else [481,322,315,318]),spec[tid]
                assert diff(ids['A_drop'],ids['B_drop'])[0]==317
                for a in 'AB':
                    assert sum(x!=y for x,y in zip(ids[a+'_base'],ids[a+'_same'],strict=True))==2
            arm='_equal' if batch=='calls' else '_plain'
            assert diff(ids['A'+arm],ids['B'+arm])[0]==spec[tid][1]
            if j<len(prev):assert prev[j]==row
            elif mode=='run':write(dest[batch],row);print(batch,tid,flush=True)
    assert len(seen)==len(digests)==288
    rec=dict(files=files,spec=spec,hashes=digests,plain=plain,lengths=lengths)
    if mode=='freeze':save(LOCK,dict(**rec,utc=datetime.now(timezone.utc).isoformat()))
    data=load(LOCK);data.pop('utc');assert data==rec
    print('PASS',mode,len(seen),plain,Counter(map(tuple,spec.values())))
if __name__=='__main__':acquire(sys.argv[1])
