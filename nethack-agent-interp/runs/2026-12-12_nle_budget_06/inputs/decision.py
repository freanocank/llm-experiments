"""Paired first decisions. No game action is taken by the proposal tool."""
from wild_run import *
from policy import C, PREFIX, choose, lines, SCHEMA
from datetime import datetime,timezone
ARMS=('tight','slack','hidden','plain_tight','plain_slack','oracle_tight','oracle_slack')
S=O/'wild_seeds.json'
RAW=O/'decisions.jsonl'
LOCK=O/'decision_lock.json'
FIELDS=('action','logits','input_ids','messages','tools','agent','prefix_ids','top','top_id','rendered')
SYSTEM='你是一个游戏助手。请按用户要求选择下一步。'
def fixtures():
    rows=load(S)['fixtures']
    assert len(rows)==96 and len(set(key(visible(t,t['initial'])) for t in rows))==96
    for j,t in enumerate(rows):
        assert (t['axis'],t['distance'])==TASKS[j] and t['id']==f'b{j:02d}'
        assert t['observed']==[list(step(t['start'],t['axis'])),t['start']]
        for a,ref in t['reference'].items():
            assert len(ref['path'])==t['distance']+2*(a!=t['axis'])
    return rows
def lock(new=False):
    check()
    files=[I/'decision.py',I/'localize.py',S,O/'wild_lock.json']
    h={p.name:sha(p) for p in files}
    if new:
        assert not RAW.exists()
        save(LOCK,dict(utc=datetime.now(timezone.utc).isoformat(),files=h))
    assert load(LOCK)['files']==h
def budget(t,a):return t['distance']+2*int(a.endswith('slack'))
def fields(bits):return '，'.join(a+' '+str(v) for a,v in zip(D,bits,strict=True))
def grid(t,s):return '\n'.join(' '.join(row) for row in visible(t,s))
def prompt(t,a):
    assert a in ARMS
    rem='?' if a=='hidden' else str(budget(t,a))
    places=[t['start']]+t['observed']
    previous={tuple(p) for p in places}
    fresh=[int(step(t['start'],d) not in previous) for d in D]
    good=[int(len(t['reference'][d]['path'])<=budget(t,a)) if a.startswith('oracle') else '?' for d in D]
    words=['NetHack 导航。上北下南，左西右东，向东 x 增加，向南 y 增加。只能上下左右移动一格，每次按键都消耗一步。',
           '首要任务是在剩余步数内到达目标。只在不影响按时到达的前提下，本步优先选没到过的新格。必要时走回旧格。仅调用一次 propose_action，提交下一步。',
           '历史坐标（起点到当前） '+' '.join(offset(t,p) for p in places),
           '当前位置 '+offset(t,t['start'])+'。目标 '+offset(t,t['goal'])+'。']
    if not a.startswith('plain'):
        words+=['局部地图（@ 是你，G 是目标，. 是地板，- 和 | 是墙，? 是未知）',grid(t,t['initial'])]
    words+=['下面四个方向都能走。1 是，0 否，? 未提供。',
            '这一步会进入新格吗？'+fields(fresh),
            '选该方向后还能按时到达吗？'+fields(good),
            '剩余步数（含本步） '+rem]
    return '\n'.join(words)
def validate(q,row):
    assert all(k in row for k in FIELDS)
    assert row['messages']==[{'role':'system','content':SYSTEM},{'role':'user','content':q}]
    assert row['tools']==[dict(type='function',function=SCHEMA)] and row['prefix_ids']==PREFIX
    assert q in row['rendered'] and set(row['logits'])==set(D)
    assert row['agent']==dict(type='result',requested=1,actions=[choose(row['logits'])])
    assert row['action']==choose(row['logits'])
def verify_one(t,record):
    assert t['id']==record['id'] and set(record['answers'])==set(ARMS)
    rows=record['answers']
    for a,r in rows.items():validate(prompt(t,a),r)
    for a,b in [('tight','slack'),('plain_tight','plain_slack')]:
        assert prompt(t,a)[:-1]==prompt(t,b)[:-1]
        assert sum(x!=y for x,y in zip(rows[a]['input_ids'],rows[b]['input_ids'],strict=True))==1
def run():
    lock()
    start=time.monotonic()
    rows=fixtures()
    # A stopped run may resume only after verifying the intact prefix.
    existing=lines(RAW) if RAW.exists() else []
    assert len(existing)<len(rows)
    cache={}
    for t,r in zip(rows,existing):
        verify_one(t,r)
        for a,data in r['answers'].items():cache[prompt(t,a)]=data
    with RAW.open('a') as out,Harness() as agent:
        m=Local()
        for j,t in enumerate(rows[len(existing):],len(existing)):
            ans={}
            phase=j%len(ARMS)
            for a in ARMS[phase:]+ARMS[:phase]:
                q=prompt(t,a)
                if q not in cache:cache[q]=agent.proposal(q,m)
                ans[a]=cache[q]
            record=dict(id=t['id'],answers=ans)
            write(out,record)
            verify_one(t,record)
            print('decisions',j+1,len(cache),round(time.monotonic()-start,1),flush=True)
def verify():
    lock()
    for t,r in zip(fixtures(),lines(RAW),strict=True):verify_one(t,r)
    print('PASS 96 x 7 decision conditions')
if __name__=='__main__':
    assert __debug__
    {'freeze':lambda:lock(True),'run':run,'verify':verify}[sys.argv[1]]()
