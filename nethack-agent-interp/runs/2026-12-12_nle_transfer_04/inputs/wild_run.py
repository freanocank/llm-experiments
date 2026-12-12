"""One new local dsh agent for each distinct observation. Native responses determine the next observation."""
import json,time,os,sys,subprocess
from pathlib import Path
from contextlib import contextmanager
from wild_design import *
from policy import Harness,Local,write
@contextmanager
def server():
    py=os.environ.get('NLE_PY',str(Path.home()/'.codex/skills/nethack_agent_player/.venv/bin/python'))
    p=subprocess.Popen([py,'-B',str(I/'wild_engine.py'),'serve'],text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    def get(t,a):
        write(p.stdin,dict(id=t['id'],actions=a))
        result=json.loads(p.stdout.readline())
        assert result['id']==t['id'] and result['seed']==t['seed'] and len(result['steps'])==len(a)
        return result
    try:yield get
    finally:
        p.stdin.close()
        assert p.wait(timeout=10)==0
def run():
    check()
    tasks=load(O/'wild_seeds.json')['fixtures']
    cache={}
    t0=time.monotonic()
    model=Local()
    with Harness() as h,server() as reset,(O/'wild_queries.jsonl').open('x') as log,(O/'wild_episodes.jsonl').open('x') as f,(O/'wild_bumps.jsonl').open('x') as f2:
        def get(prompt):
            k=key(prompt)
            if k not in cache:
                r=h.proposal(prompt,model)
                cache[k]=r
                write(log,dict(query=k,result=r))
            return cache[k]
        for t in tasks:
            for arm in ARMS:
                ep=reset(t,[])
                actions=[]
                queries=[]
                while ep['status']=='active':
                    d,k=decision(t,ep,arm,get)
                    actions.append(d)
                    queries.append(k)
                    z=reset(t,actions)
                    assert z['steps'][:-1]==ep['steps']
                    ep=z
                write(f,dict(id=t['id'],arm=arm,actions=actions,queries=queries,episode=ep))
            actions=[t['bump']]*2
            ep=reset(t,actions)
            assert all(not step['moved'] for step in ep['steps'])
            proposals={a:decision(t,ep,a,get) for a in ARMS[:4]}
            write(f2,dict(id=t['id'],actions=actions,proposals=proposals,episode=ep))
            print(t['id'],len(cache),'new proposals cumulative',round(time.monotonic()-t0,2),'s',flush=True)
if __name__=='__main__':
    assert __debug__
    run()
