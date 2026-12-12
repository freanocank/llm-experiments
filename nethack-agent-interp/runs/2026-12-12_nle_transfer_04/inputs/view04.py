"""Package only measured rows and step-by-step records. No network at view time."""
from policy import lines,I,O
import json,sys
def inputs():
    read=lambda n:lines(O/(n+'.jsonl'))
    get=lambda r,k:{key:r[key] for key in k.split()}
    cases={}
    for r in read('transfer'):
        cases[r['id']]=dict(**get(r,'id family condition variant grid route goal optimal action pred logits'),shifts={k:get(v,'action logits') for k,v in r['patch'].items()})
    from checker04 import rule
    flip={}
    runs={r['id']:r for r in read('checker_calls')}
    for r in sorted(read('checker_maps'),key=lambda r:r['id']):
        x=runs[r['id']]
        flip.setdefault(r['id'][:-2],[]).append(dict(**get(r,'id condition grid goal optimal route'),rule=rule(r),
            raw=get(x['raw'],'action logits'),steer=get(x['steer'],'action logits')))
    assert len(flip)==64 and all(len(z)==2 for z in flip.values())
    for tag in ('1p5b','7b'):
        for r in read('replica04_'+tag):
            assert r['grid']==cases[r['id']]['grid']
            cases[r['id']][tag]=get(r,'action logits')
    traps={r['id']:dict(safe=r['safe'],pit=r['pit'],observations={}) for r in read('memory_cases')}
    for r in read('memory_ledger'):
        row=get(r,'action logits')
        if 'messages' in r:
            msg=r['messages'][1]['content'].splitlines()
            grid=[x.replace(' ','') for x in msg[1:10]]
            assert len(grid)==9 and all(len(x)==9 for x in grid)
            row.update(grid=grid,prompt='\n'.join(msg[10:]))
        traps[r['id']]['observations'][r['kind']]=row
    search={r['id']:dict(screen=r['screen'],observations={}) for r in read('search_frames')}
    for r in read('search_agent'):
        msg=r['messages'][1]['content'].splitlines()
        search[r['id']]['observations'][r['condition']]=dict(**get(r,'action logits'),prompt='\n'.join(msg[11:]))
    fixtures={r['id']:r for r in json.loads((O/'wild_seeds.json').read_bytes())['fixtures']}
    wild={}
    for r in read('wild_episodes'):
        t=fixtures[r['id']]
        x0,y0=t['start']
        def frame(screen,x,y,action=None,moved=True):
            g=[]
            cx,cy=max(x-4,min(x+4,x0)),max(y-4,min(y+4,y0))
            for j in range(cy-4,cy+5):
                line=''
                for i in range(cx-4,cx+5):
                    token=screen[j][i] if 0<=j<len(screen) and 0<=i<len(screen[j]) else ' '
                    if (i,j)==(x,y):token='@'
                    elif [i,j]==t['goal']:token='G'
                    elif token in '|-':token='#'
                    elif token in '<>':token='.'
                    elif token==' ':token='?'
                    line+=token
                g.append(line)
            assert "".join(g).count("@")==1
            return dict(g=g,x=x-x0,y=y-y0,a=action,moved=moved)
        frames=[frame(t['initial']['screen'],x0,y0)]
        for s in r['episode']['steps']:frames.append(frame(s['frame']['screen'],*s['position'],s['direction'],s['moved']))
        wild.setdefault(r['id'],{})[r['arm']]=dict(seed=t['seed'],frames=frames,status=r['episode']['status'])
    assert (len(cases),len(traps),len(search),len(wild))==(256,16,24,8)
    assert all(len(val)==7 for val in wild.values())
    return dict(flip=flip,cases=dict(sorted(cases.items())),traps=traps,search=search,wild=wild)
def page():
    data=json.dumps(inputs(),ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    text=(I/'view04.html').read_text().replace('/*data*/null',data)
    assert len(text.encode())<1000000
    return text
if __name__=='__main__':
    doc=page()
    p=O/'review.html'
    if sys.argv[1:]==['create']:
        with p.open('x') as f:f.write(doc)
    assert doc==p.read_text()
    print('PASS embedded cases',len(doc.encode()),'bytes')
