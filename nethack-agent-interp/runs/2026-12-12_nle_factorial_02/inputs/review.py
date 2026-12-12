"""Build a portable, offline review page from the run's actual observations."""
import sys,json
from pathlib import Path
from stats import read,index,D,IDS,GOALS,ARMS,O
from study import correct,OPP
def packed(r):
    return dict(z=[r['logits'][g] for g in D],a=r['action'])
def build():
    base=index(read('neutral'))
    steps=index(read('steps'),('id','goal','first'))
    maps={r['id']:r for r in read('maps') if r['split']=='test'}
    hints=index(read('factorial'),('id','goal','hint'))
    patch=index(read('transfer'),('id','goal','kind'))
    sub=index(read('subspace'),('id','goal','kind'))
    path=index(read('executions'),('id','goal','arm'))
    dual=index(read('binding'),('id','goal','mark'))
    probe=index(json.loads((O/'probe.json').read_text())['readouts']['L24_O16']['predictions'])
    dual_probe=index(json.loads((O/'binding_probe.json').read_text())['readouts']['L24_O16']['predictions'],('id','display_G','mark'))
    camera=index(read('camera'))
    located=index(json.loads((O/'camera_probe.json').read_text())['readouts']['L24_O16']['predictions'])
    stats=json.loads((O/'statistics.json').read_text())
    bias=json.loads((O/'calibration.json').read_text())
    compact=index(read('compact'))
    trials={}
    for i,g in GOALS:
        u=base[i,g]
        cases={}
        for arm in ARMS:
            p=path[i,g,arm]
            f=p['actions'][0]
            alt=steps[i,g,f]
            cases[arm]=dict(actions=p['actions'],success=p['success'],screens=[s['grid'] for s in p['steps']],
                    second=packed(alt),hash=p['hash'],position=p['position'])
        marks={}
        for m in ['G','X']:
            rec=dual[i,g,m] if m=='G' else dual[i,OPP[g],m]
            prompt=rec['messages'][-1]['content']
            screen=[s.replace(' ','') for s in prompt.splitlines()[1:10]]
            if m=='G':display=screen
            else:assert display==screen
            marks[m]=dict(**packed(rec),goal=rec['goal'],stem=prompt.splitlines()[0],prediction=dual_probe[i,g,m]['prediction'])
        trials[i+'-'+g]=dict(grid=maps[i]['grids'][g],seed=maps[i]['seed'],position=maps[i]['start'],target=maps[i]['targets'][g],
          camera=dict(**packed(camera[i,g]),grid=camera[i,g]['grid'],prediction=located[i,g]['prediction'],absolute=camera[i,g]['absolute'],centered=camera[i,g]['centered']),
          raw=packed(u),compact=packed(compact[i,g]),proposal=correct(u,1),arms=cases,
          hints={d:packed(hints[i,g,d]) for d in D},dual=marks,display=display,
          patches={k:packed(patch[i,g,k]) for k in ['self','early','patch','same','random0','random1','random2','last']},
          projection={k:packed(sub[i,g,k]) for k in ['projection','remainder']},
          probe=probe[i,g]['prediction'],length=len(u['input_ids']))
    assert len(trials)==192
    return dict(trials=trials,bias=bias,summary={k:stats['arrival'][k]['k'] for k in ARMS},stem=base['t00','north']['messages'][-1]['content'].splitlines()[0])
if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    val=json.dumps(build(),ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<',r'\u003c')
    tpl=(O.parent/'inputs/review.html').read_text()
    assert tpl.count('STUDY_PAYLOAD')==1
    html=tpl.replace('STUDY_PAYLOAD',val)
    out=O/'review.html'
    if sys.argv[1:]==['--create']:
        with out.open('x') as f:f.write(html)
    else:assert not sys.argv[1:] and out.read_text()==html
    print('PASS 192 states with episode references, scores, alternate interventions and dual-marker inputs.')
