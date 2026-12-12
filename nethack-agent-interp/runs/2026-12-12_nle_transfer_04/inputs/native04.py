"""Independent native-engine check. Never score BFS continuations as learned trajectories."""
from policy import O,lines,write
from maps import path,point,go
import sys,os,json,tempfile
def run(action):
    from engine import Game
    def query(r,game):
        g=r['grid'];n=r['distance'];p=point(g,'@')
        branches={}
        for arm,d in dict(reference=r['optimal'],raw=r['action'],steer=r['patch']['steer']['action'],erase=r['patch']['erase']['action']).items():
            route=[d]+path(g,go(g,p,d))
            assert len(route)==n+(0 if d==r['optimal'] else 2)
            steps=route[:n]
            ep=game.replay(steps)
            assert ep==game.replay(steps)
            assert ep['success']==(d==r['optimal']) and all(z['moved'] for z in ep['steps'])
            branches[arm]=dict(actions=steps,success=ep['success'],position=ep['position'],keys=[z['keys'] for z in ep['steps']],
                 frames=[dict(position=z['position'],hash=z['hash'],moves=z['moves'],depth=z['depth']) for z in ep['steps']])
        return dict(id=r['id'],seed=r['seed'],initial=game.initial,branches=branches)
    rows=lines(O/'transfer.jsonl')
    assert len(rows)==256
    p=O/'native.jsonl'
    if action=='create':assert not p.exists()
    with tempfile.TemporaryDirectory(dir=O) as scratch:
        tmp=os.path.join(scratch,'data')
        with open(tmp,'x') as f:
            for j,r in enumerate(rows,1):
                with Game(r['grid'],r['seed']) as game:write(f,query(r,game))
                if j%32==0:print('native',j,flush=True)
        if action=='create':os.link(tmp,p)
        else:assert p.read_bytes()==open(tmp,'rb').read()
def verify():
    data=lines(O/'native.jsonl')
    assert len(data)==256
    for z,r in zip(data,lines(O/'transfer.jsonl'),strict=True):
        assert z['id']==r['id'] and z['seed']==r['seed'] and z['initial']['grid']==r['grid']
        for k,d in dict(reference=r['optimal'],raw=r['action'],steer=r['patch']['steer']['action'],erase=r['patch']['erase']['action']).items():
            g=r['grid'];pos=point(g,'@')
            ep=z['branches'][k]
            assert ep['actions'][0]==d and len(ep['actions'])==7
            for step,frame,keys in zip(ep['actions'],ep['frames'],ep['keys'],strict=True):
                assert keys.strip()==dict(north='k',east='l',south='j',west='h')[step]
                pos=go(g,pos,step)
                assert list(pos)==frame['position'] and frame['depth']==1
            assert ep['success']==(pos==point(g,'G'))==(d==r['optimal'])
    print('PASS native layouts, 1024 trajectories',{k:sum(x['branches'][k]['success'] for x in data) for k in data[0]['branches']})
if __name__=='__main__':
    assert sys.argv[1:] in (['create'],['verify'],['native'])
    if sys.argv[1]!='verify':run(sys.argv[1])
    verify()
