"""Enumerate first actions, then follow the fixed policy from each actual NLE observation."""
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

import policy

I=policy.I
O=policy.O
ROOT=I.parent
DIRECTIONS=tuple(policy.DIR)
ROUTE_LOCK=ROOT/'routes-lock.json'
LOCKED=('inputs/routes.py','inputs/verify_routes.py','inputs/nle_lab.py','inputs/policy.py',
        'inputs/config.json','inputs/dsh.mjs','inputs/lock.py','outputs/fixtures.jsonl')


def freeze():
    from lock import check
    check()
    doc={'created_utc':datetime.now(timezone.utc).isoformat(),
         'sha256':{f:policy.sha(ROOT/f) for f in LOCKED},
         'policy':'Force one cardinal move, then use only each current cropped view, Route hint: unknown, fresh dsh Agent. Cache by identical question UTF-8 SHA-256.',
         'rules':'Stop at goal, prompt, terminal or five actions. success = final coordinates match, clean = reason goal. Prefix replay reinitializes NLE from original seeds.'}
    with ROUTE_LOCK.open('x') as f:
        json.dump(doc,f,indent=2,ensure_ascii=False)
        f.write('\n')


@contextmanager
def engine():
    py=Path(os.getenv('NLE_PYTHON', Path.home()/'.codex/skills/nethack_agent_player/.venv/bin/python'))
    proc=subprocess.Popen([str(py),'-B',str(I/'nle_lab.py'),'serve'],text=True,
                           stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    def replay(ident,actions):
        policy.write(proc.stdin,dict(id=ident,actions=actions))
        state=json.loads(proc.stdout.readline())
        assert state['id']==ident
        return state
    try:
        yield replay
    finally:
        if proc.poll() is None:
            proc.stdin.close()
            proc.wait(timeout=10)
        if proc.returncode!=0:raise RuntimeError('NLE service failed')


def digest(prompt):
    return hashlib.sha256(prompt.encode('utf-8')).hexdigest()


def pack(state,refs):
    acts=[s['action'] for s in state['steps']]
    return dict(id=state['id'],seed=state['seed'],first=acts[0],actions=acts,
                steps=state['steps'],reason=state['reason'],position=state['position'],
                target=state['target'],success=state['position']==state['target'],
                clean=state['reason']=='goal',continuations=refs,hash=state['hash'])


def run():
    freeze()
    start=time.monotonic()
    group=[r for r in policy.lines(O/'fixtures.jsonl') if r['split']=='test']
    assert len(group)==64 and len(DIRECTIONS)==4
    with engine() as replay, (O/'scripted.jsonl').open('x') as control:
        for row in group:
            true=row['goal_dir']
            for strategy,acts in [('straight',[true]*3),('recover',[row['wrong_dir']]+[true]*4)]:
                state=replay(row['id'],acts)
                assert state['done']
                policy.write(control,dict(strategy=strategy,**pack(state,[])))
    print('scripted done',flush=True)
    local=policy.Local()
    cache={}
    calls=0
    with engine() as replay,policy.Harness() as harness, (O/'continuations.jsonl').open('x') as fc, (O/'paths.jsonl').open('x') as fp:
        for i,row in enumerate(group,1):
            for first in DIRECTIONS:
                actions=[first]
                refs=[]
                state=replay(row['id'],actions)
                while not state['done']:
                    assert len(actions)<5
                    q=policy.question(state['grid'])
                    key=digest(q)
                    calls+=1
                    if key not in cache:
                        out=harness.proposal(q,local)
                        assert out['action'] in DIRECTIONS
                        policy.write(fc,dict(id=key,grid=state['grid'],condition='none',**out))
                        cache[key]=(q,out['action'])
                    assert cache[key][0]==q
                    refs.append(key)
                    actions.append(cache[key][1])
                    last=state
                    state=replay(row['id'],actions)
                    assert state['steps'][:-1]==last['steps']
                result=pack(state,refs)
                assert result['actions']==actions and result['target']==row['target']
                policy.write(fp,result)
            print('routes',i,'of',len(group),'decisions',calls,'unique',len(cache),'seconds',round(time.monotonic()-start,1),flush=True)
    print('finished',datetime.now(timezone.utc).isoformat(),flush=True)


if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    run()
