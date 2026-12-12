"""Four native first-action checks per checker layout. No inference.
Score only the first nine directions. Log the two extra recovery steps
separately on failures. BFS controls every direction after the first one.
"""
import hashlib,json,sys
from collections import Counter
from policy import O,lines,choose
from maps import go,path,point,question,D
from checker04 import rule

DEST=O/'checker_native.jsonl'
KEY=dict(north='k',east='l',south='j',west='h')
ARMS=('reference','raw','steer','rule')
def cases():
    rows=lines(O/'checker_maps.jsonl')
    calls=lines(O/'checker_calls.jsonl')
    by_id={q['id']:q for q in calls}
    assert len(rows)==len(calls)==len(by_id)==len({q['seed'] for q in rows})==128
    assert set(by_id)=={q['id'] for q in rows}
    for r in rows:
        a=by_id[r['id']]
        assert a['raw']['messages'][1]['content']==question(r['grid'])
        for k in ('raw','steer'):
            assert a[k]['agent']['actions']==[a[k]['action']]==[choose(a[k]['logits'])]
        yield r,dict(reference=r['optimal'],raw=a['raw']['action'],steer=a['steer']['action'],rule=rule(r))
def plan(r,d):
    g=r['grid']
    p=point(g,'@')
    assert p==(4,4) and r['route']==path(g) and len(r['route'])==9
    routes={a:[a]+path(g,go(g,p,a)) for a in D}
    assert all(go(g,p,a)!=p and len(v)==(9 if a==r['optimal'] else 11) for a,v in routes.items())
    return routes[d]
def frame(s):
    return {k:s[k] for k in ('position','hash','moves','depth','moved','action','keys','done')}
def generate():
    from engine import Game
    data=[]
    for n,(r,arms) in enumerate(cases(),1):
        with Game(r['grid'],r['seed']) as game:
            branches={}
            initial=game.initial
            for k,d in arms.items():
                route=plan(r,d)
                budget=route[:9]
                ep=game.replay(budget)
                assert ep==game.replay(budget) and ep['initial']==initial
                assert ep['success']==(d==r['optimal']) and len(ep['steps'])==9
                assert all(s['moved'] for s in ep['steps'])
                recovery=[]
                if not ep['success']:
                    ext=game.replay(route)
                    assert ext==game.replay(route) and ext['success'] and ext['initial']==initial
                    assert ext['steps'][:9]==ep['steps'] and len(ext['steps'])==11
                    recovery=list(map(frame,ext['steps'][9:]))
                branches[k]=dict(actions=budget,success=ep['success'],position=ep['position'],
                    keys=[s['keys'] for s in ep['steps']],frames=list(map(frame,ep['steps'])),
                    recovery_only=recovery)
            data.append(dict(id=r['id'],seed=r['seed'],condition=r['condition'],initial=initial,
                source_sha256=ep['source_sha256'],archive_sha256=ep['archive_sha256'],branches=branches))
        if n%16==0:print('native checker',n,flush=True)
    return data
def audit(records):
    counters={arm:Counter() for arm in ARMS}
    count=Counter()
    for z,(r,arms) in zip(records,cases(),strict=True):
        assert all(z[k]==r[k] for k in ('id','seed','condition'))
        assert len(z['source_sha256'])==len(z['archive_sha256'])==64
        initial=z['initial']
        assert initial['grid']==r['grid'] and initial['position']==[4,4] and initial['depth']==1
        stamp=hashlib.sha256(json.dumps(initial['frames'][-1],sort_keys=True,ensure_ascii=True,separators=(',',':')).encode()).hexdigest()
        assert stamp==initial['hash'] and tuple(z['branches'])==ARMS
        goal=point(r['grid'],'G')
        for k,d in arms.items():
            counters[k][r['condition']+'_n']+=1
            ep=z['branches'][k]
            seq=plan(r,d)
            assert ep['actions']==seq[:9] and len(ep['frames'])==9 and ep['keys']==[f['keys'] for f in ep['frames']]
            assert ep['success']==(ep['position']==list(goal))==(d==r['optimal'])
            assert len(ep['recovery_only'])==(0 if ep['success'] else 2)
            counters[k][r['condition']]+=int(ep['success'])
            count['routes']+=1
            count['success']+=int(ep['success'])
            p=(4,4)
            for j,(a,s) in enumerate(zip(seq,ep['frames']+ep['recovery_only'],strict=True),1):
                q=go(r['grid'],p,a)
                assert s['action']==a and s['keys'].rstrip(' ')==KEY[a]
                assert s['position']==list(q) and q!=p and s['depth']==1 and s['moved']
                assert s['done']==(q==goal)==(j==len(seq)) and len(s['hash'])==64
                if j==9:assert s['position']==ep['position']
                count['budget_moves' if j<=9 else 'recovery_moves']+=1
                count['more_keys']+=len(s['keys'])-1
                p=q
    assert len(records)==128 and count['routes']==512 and count['budget_moves']==4608
    if (O/'checker_summary.json').exists():
        summ=json.loads((O/'checker_summary.json').read_bytes())
        for k in ('raw','steer','rule'):
            for c in ('key','sham'):
                assert counters[k][c]==summ[k][c]['correct'] and counters[k][c+'_n']==summ[k][c]['n']
    print('PASS checker native replay',dict(count),{k:dict(x) for k,x in counters.items()})
if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['create'],['verify'],['native'])
    mode=sys.argv[1]
    if mode!='verify':
        if mode=='create':assert not DEST.exists()
        data=generate()
        audit(data)
        payload=''.join(json.dumps(r,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n' for r in data).encode()
        if mode=='create':
            with DEST.open('xb') as stream:stream.write(payload)
        assert DEST.read_bytes()==payload
    audit(lines(DEST))
