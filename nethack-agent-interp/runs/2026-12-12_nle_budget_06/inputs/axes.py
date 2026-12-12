"""Post hoc coordinate convention check, held-out 32 tight prompts."""
from decision import *
from collections import Counter
Z=O/'axes_calls.jsonl'
A=O/'axes_lock.json'
LAST=64
MODES=('base','x','y','xy','omit')
def seal(new=False):
    lock()
    h={p.name:sha(p) for p in (LOCK,I/'axes.py',I/'axes.md')}
    if new:
        assert not Z.exists() and len(lines(RAW))<=LAST
        save(A,dict(utc=datetime.now(timezone.utc).isoformat(),files=h,observed=len(lines(RAW))))
    assert load(A)['files']==h and load(A)['observed']<=LAST
def text(t,a):
    original=prompt(t,'tight')
    if a=='base':return original
    before='向东 x 增加，向南 y 增加。'
    if a=='omit':
        return '\n'.join(z for z in original.replace(before,'').splitlines() if not z.startswith(('历史坐标','当前位置')))
    sx=-1 if 'x' in a else 1
    sy=-1 if 'y' in a else 1
    def coords(p):
        x,y=(p[j]-t['start'][j] for j in (0,1))
        return str((sx*x,sy*y))
    after=('向西' if sx<0 else '向东')+' x 增加，'+('向北' if sy<0 else '向南')+' y 增加。'
    parts=original.replace(before,after).splitlines()
    assert len(parts)==18 or parts[4].startswith('局部地图')
    parts[2]='历史坐标（起点到当前） '+' '.join(coords(p) for p in [t['start']]+t['observed'])
    parts[3]='当前位置 '+coords(t['start'])+'。目标 '+coords(t['goal'])+'。'
    return '\n'.join(parts)
def collect():
    seal()
    rows=lines(Z) if Z.exists() else []
    with Z.open('a') as f,Harness() as h:
        m=Local()
        for j,t in enumerate(fixtures()[LAST:]):
            if j<len(rows):
                assert rows[j]['id']==t['id']
                for a in MODES[1:]:validate(text(t,a),rows[j]['answers'][a])
                continue
            ans={a:h.proposal(text(t,a),m) for a in MODES[1:]}
            write(f,dict(id=t['id'],answers=ans))
            print('axis',t['id'],flush=True)
def analyze(mode):
    seal()
    stats={}; details=[]
    for t,r,z in zip(fixtures()[LAST:],lines(RAW)[LAST:],lines(Z),strict=True):
        assert t['id']==r['id']==z['id'] and set(z['answers'])==set(MODES[1:])
        rows={'base':r['answers']['tight'],**z['answers']}
        axis=t['axis']
        main='x' if D[axis][0] else 'y'
        off='y' if main=='x' else 'x'
        mapping={'base':'base','main':main,'off':off,'both':'xy','omit':'omit'}
        details.append(dict(id=t['id'],target=axis,actions={label:rows[a]['action'] for label,a in mapping.items()}))
        for k,a in mapping.items():
            q=text(t,a);validate(q,rows[a])
            assert grid(t,t['initial']) in q
            assert q.split('局部地图')[1]==text(t,'base').split('局部地图')[1]
            if a!='omit':
                import re
                pairs=[(int(u),int(v)) for u,v in re.findall(r'\((-?\d+), (-?\d+)\)',q)]
                assert len(pairs)==5
                decoded=[[t['start'][0]+x*(-1 if '向西 x 增加' in q else 1),t['start'][1]+y*(-1 if '向北 y 增加' in q else 1)] for x,y in pairs]
                assert decoded==[t['start']]+t['observed']+[t['start'],t['goal']]
            def tie(row):
                v=list(row['logits'].values())
                return v.count(max(v))>1
            orig=rows['base']['action'];direction=rows[a]['action']
            vals=rows[a]['logits']
            c=stats.setdefault(main,{}).setdefault(k,Counter())
            c.update(dict(n=1,old=int(direction==axis),away=int(direction==OPPOSITE[axis]),
                          perpendicular=int(direction not in (axis,OPPOSITE[axis])),
                          changed=int(direction!=orig),gain=int(direction==axis!=orig),loss=int(orig==axis!=direction),
                          tie=int(tie(rows[a])),clean_change=int(direction!=orig and not (tie(rows[a]) or tie(rows['base']))),
                          margin=vals[axis]-max(vals[d] for d in D if d!=axis)))
    for group in stats.values():
        for c in group.values():
            assert c['n']==16
            c['margin']/=16
    doc=dict(n=32,stats=stats,items=details)
    dest=O/'axes.json'
    if mode=='create':save(dest,doc)
    assert load(dest)==doc
    print('PASS coordinate recoding and 32 x 5 choices')
if __name__=='__main__':
    assert __debug__
    task=sys.argv[1];assert task in {'freeze','collect','create','verify'}
    if task in ('create','verify'):analyze(task)
    elif task=='freeze':seal(True)
    else:collect()
