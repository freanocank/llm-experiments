"""Compare signed coordinate tables under true and exchanged bindings."""
from probe import I,O,LOCK,MAP,design,renderer,validate,load,save,sha,key,lines,write,Harness,Local,ExitStack,datetime,timezone,sys,random
K=O/'coord_lock.json';E=O/'coord_calls.jsonl';P=O/'policies.jsonl'
A=('neutral','coords','swapped')
AB={'A':'C','B':'D'}
def question(text,arm,offsets,frame=None):
    rows=text.splitlines();assert len(rows)==13
    if frame:
        g=list(map(list,frame['grid']))
        for k,(dx,dy) in offsets.items():
            assert g[4+dy][4+dx]=='.';g[4+dy][4+dx]=AB[k]
        rows[2:11]=[' '.join(row) for row in g]
        rows[-1]='只剩一步。每步只走一格，不能斜走。请选择能按时到达目的地的下一步，只调用一次 propose_action。'
    if arm!='neutral':
        vals=[offsets[k] for k in ('AB' if arm=='coords' else 'BA')]
        marks=['%s (%+d,%+d)'%(AB[k],*p) for k,p in zip('AB',vals,strict=True)]
        rows.insert(-1,'以 @ 为原点，横坐标向右为正，纵坐标向下为正。两个地点的相对坐标为'+'，'.join(marks)+'。')
    return '\n'.join(rows)
def jobs():
    frames={(z['id'],z['first']):z for z in lines(O/'routes.jsonl')}
    ts={t['id']:t for t in load(MAP)['fixtures']};jobs=[]
    for m,q in design():
        if m['arm']!='neutral' or m['key'][0]!='o':continue
        tid=m['id'];t=ts[tid]
        off={k:[a-b for a,b in zip(t['targets'][k]['goal'],t['start'],strict=True)] for k in 'AB'}
        for arm in A:jobs.append((dict(id=tid,goal=m['key'][1],arm=arm),q,off))
    assert len(jobs)==144 and len(frames)==96
    random.Random(12121217).shuffle(jobs);return jobs,frames
def inspect(tasks,frames):
    render=renderer();digests={};lengths=[]
    for m,q,off in tasks:
        if m['arm']!='neutral':continue
        for action in [None,'north','east','south','west']:
            frame=frames[m['id'],action] if action else None
            posts={}
            for a in A:
                p=question(q,a,frame['offsets'] if frame else off,frame)
                s,x=render(p);digests[key(p)]=key([s,x]);posts[a]=x
            x,y=posts['coords'],posts['swapped'];assert x!=y and len(x)==len(y)
            # All coordinate words come after the target, only the two signed pairs change.
            d=[j+1 for j,(u,v) in enumerate(zip(x,y,strict=True)) if u!=v]
            assert min(d)>445 and len(d)<=8
            lengths.append(len(x))
    assert len(digests)==720 and len(lengths)==240
    print('PASS token match',len(lengths),min(lengths),max(lengths))
    return digests
def run(mode):
    ts,frames=jobs()
    h={p.name:sha(p) for p in [I/'coords.py',I/'coord_plan.md',I/'probe.py',I/'config.json',I/'policy.py',I/'dsh.mjs',O/'routes.jsonl',O/'route_lock.json',MAP,LOCK]}
    if mode=='freeze':
        assert not E.exists() and not P.exists() and not K.exists()
        save(K,dict(files=h,digests=inspect(ts,frames),utc=datetime.now(timezone.utc).isoformat()))
        return
    assert load(K)['files']==h;digests=load(K)['digests']
    if mode=='full':assert inspect(ts,frames)==digests
    old=lines(E) if E.exists() else []
    assert len(old)<=144 and (mode=='run' or len(old)==144)
    policies=[]
    with ExitStack() as stack:
        if len(old)<144:
            model=Local();agent=stack.enter_context(Harness());out=stack.enter_context(E.open('a'))
        for j,(m,q,off) in enumerate(ts):
            row=m.copy();arm=m['arm'];frame=None
            for step in ('first','second'):
                p=question(q,arm,frame['offsets'] if frame else off,frame)
                z=old[j][step] if j<len(old) else agent.proposal(p,model)
                validate(p,z);assert digests[key(p)]==key([z['rendered'],z['input_ids']])
                row[step]=z
                if step=='first':
                    frame=frames[m['id'],z['action']];row['observed_hash']=frame['frame']['hash']
            if j<len(old):assert row==old[j]
            else:
                write(out,row)
                if (j+1)%8==0:print(datetime.now(timezone.utc).isoformat(),j+1,flush=True)
            policies.append(dict(**m,first=row['first']['action'],second=row['second']['action']))
    if mode=='run' and not P.exists():
        with P.open('x') as f:
            for x in policies:write(f,x)
    assert lines(P)==policies
    print('PASS paired tables and 288 decisions')
if __name__=='__main__':
    assert __debug__ and sys.argv[1] in ('freeze','run','verify','full')
    run(sys.argv[1])
