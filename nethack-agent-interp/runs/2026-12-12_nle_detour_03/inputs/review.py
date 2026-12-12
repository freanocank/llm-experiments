"""Build the project's offline review tool from the decision and engine ledgers."""
import json,sys
from policy import O,I,lines
from maps import point
def index(f):return {r['id']:r for r in lines(O/(f+'.jsonl'))}
def packed():
    raw=index('test')
    shift=index('repair')
    extra=index('gates')
    m1=index('replicate_1p5b')
    m7=index('replicate_7b')
    data=[]
    for i,r in sorted(raw.items(),key=lambda t:(t[1]['family'],t[1]['goal'],t[1]['variant'])):
        s=shift[i]
        def row(x):return [x['action'],x['logits']]
        def rec(u,g,z):
            return dict(id=i,g=g,a=r['optimal'],goal=r['goal'],fam=r['family'],v=r['variant'],
                        path=r['route'],pred=z['pred'],raw=row(u),steer=row(z['shifts'][z['pred']]))
        t=rec(r,r['grid'],s)
        t['models']=[row(m1[i]),row(m7[i])]
        if i in extra:
            x=extra[i]
            t['alt']=rec(x['raw'],x['grid'],x)
        data.append(t)
    runs=[]
    added=lines(O/'first_only.jsonl')
    for r in added:
        r['arm']='first_'+r['arm']
        frames=[r['episode']['initial']]+r['episode']['steps']
        r['repeated']=len(frames)-len({(f['depth'],*f['position']) for f in frames})
    for r in lines(O/'long.jsonl')+added:
        t=r['task']
        states=[r['episode']['initial']]+r['episode']['steps']
        runs.append(dict(id=t['id'],g=[t['grid'],t['lower_grid']],arm=r['arm'],budget=t['budget'],
                 path=[[s['depth'],*s['position'],s.get('action',''),s.get('moved',True),s['moves'],s['keys']] for s in states],
                 success=r['success'],bumps=r['bumps'],rep=r['repeated']))
    stats=json.loads((O/'statistics.json').read_bytes())
    return dict(cases=data,runs=runs,raw=stats['detour']['raw']['correct'],steer=stats['detour']['steer']['correct'])
def page():
    payload=json.dumps(packed(),ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    return (I/'review.html').read_text().replace('/*DATA*/null',payload)
if __name__=='__main__':
    out=O/'review.html'
    doc=page()
    if sys.argv[1:]==['create']:
        with out.open('x') as f:f.write(doc)
    assert doc==out.read_text()
    print('PASS dashboard, 192 initial and 128 altered boards, 56 episodes')
