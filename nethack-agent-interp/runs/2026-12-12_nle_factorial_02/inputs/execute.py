"""NLE 1.3.0 only. Re-execute each two-step command and all 16 possible sequences.

Use 'generate' for the initial immutable artifacts. Use 'verify' to re-open
the original seed for each trace and compare all recorded rows byte for byte.
The two-step budget belongs to this probe, not to nle_lab's general engine.
"""
from collections import Counter
from itertools import product
from pathlib import Path
import argparse
import hashlib
import json
import nle
import nle_lab as lab

BASE=Path(__file__).resolve().parents[1]
OUT=BASE/'outputs'
ARMS=('raw','calibrated','forced_raw','forced_calibrated')
DIRECTIONS=('north','east','south','west')
MAPS=OUT/'maps.jsonl'
COMMANDS=OUT/'commands.jsonl'
PATHS=OUT/'executions.jsonl'
ALL=OUT/'feasibility.jsonl'
CHECKS=OUT/'execution_checks.json'


def load(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def emit(handle,obj,verify):
    blob=(lab.canonical(obj)+'\n').encode('ascii')
    if verify:
        if handle.readline()!=blob:
            raise ValueError(f'{handle.name} diverged for {obj["id"]}, {obj["goal"]}, {obj["actions"]}')
    else:
        handle.write(blob)


def state(row,goal):
    return dict(id=row['id'],seed=row['seed'],start=row['start'],hash=row['hash'],
                grid=row['grids'][goal],target=row['targets'][goal])


def expected_grid(row,goal,first):
    grid=[s.replace('G','.') for s in row['routes'][first]['steps'][0]['grid']]
    x,y=[t-p+4 for t,p in zip(row['targets'][goal],row['start'],strict=True)]
    grid[y]=grid[y][:x]+'G'+grid[y][x+1:]
    return grid


def simulate(env,row,goal,actions):
    result=lab.replay(env,state(row,goal),actions)
    assert len(result['steps'])==2 and [step['action'] for step in result['steps']]==actions
    one,two=result['steps']
    assert one['status']=='active' and one['position']==lab.move(row['start'],actions[0])
    assert one['grid']==expected_grid(row,goal,actions[0])
    assert one['hash']==row['routes'][actions[0]]['steps'][0]['hash']
    # A marker is rendered in the view only. It does not affect the game.
    success=result['position']==result['target']
    clean=success and result['reason']=='goal'
    assert two['hash']==result['hash'] and two['position']==result['position']
    return dict(goal=goal,actions=actions,success=success,clean=clean,
                stop='budget' if result['reason']=='active' else result['reason'],**result)


def compact(data):
    keep=('id','seed','goal','actions','success','clean','target','position','hash','reason','stop')
    return dict(step1_hash=data['steps'][0]['hash'],**{k:data[k] for k in keep})


def run(verify):
    assert nle.__version__=='1.3.0'
    rows={r['id']:r for r in load(MAPS) if r['split']=='test'}
    assert sorted(rows)==[f't{i:02d}' for i in range(48)]
    commands=load(COMMANDS)
    keys={(r['id'],r['goal'],r['arm']) for r in commands}
    assert len(commands)==len(keys)==768 and keys==set(product(rows,DIRECTIONS,ARMS))
    assert all(isinstance(r['actions'],list) and len(r['actions'])==2 and
               all(x in DIRECTIONS for x in r['actions']) for r in commands)
    assert all(r['actions'][0]==r['goal'] for r in commands if r['arm'].startswith('forced_'))
    if not verify:assert all(not p.exists() for p in (ALL,PATHS,CHECKS))
    mode='rb' if verify else 'xb'
    enumeration={}
    possible=Counter()
    states=Counter()
    with lab.isolated() as env, ALL.open(mode) as dest:
        for rid,goal,a,b in product(sorted(rows),DIRECTIONS,DIRECTIONS,DIRECTIONS):
            trial=simulate(env,rows[rid],goal,[a,b])
            assert trial['success']==trial['clean']==(a==b==goal),(rid,goal,a,b,trial['position'])
            signature=(rid,goal,a,b)
            enumeration[signature]=compact(trial)
            emit(dest,enumeration[signature],verify)
            if trial['success']:possible[(rid,goal)]+=1
            states[trial['stop']]+=1
        if verify:assert not dest.read()
    assert len(enumeration)==3072 and len(possible)==192 and set(possible.values())=={1}
    groups={a:Counter() for a in ARMS}
    # Fresh engine for the actual commands. Never look up an outcome in place of execution.
    with lab.isolated() as env, PATHS.open(mode) as dest:
        for command in commands:
            rid=command['id']
            goal=command['goal']
            arm=command['arm']
            acts=command['actions']
            trial=simulate(env,rows[rid],goal,acts)
            assert compact(trial)==enumeration[rid,goal,*acts]
            if acts==[goal,goal]:
                ref=rows[rid]['routes'][goal]
                assert all(trial[k]==ref[k] for k in ref)
            emit(dest,dict(arm=arm,**trial),verify)
            g=groups[arm]
            g.update(n=1,first_correct=int(acts[0]==goal),second_matches_goal=int(acts[1]==goal),
                     success=int(trial['success']),clean=int(trial['clean']))
            g['stop_'+trial['stop']]+=1
        if verify:assert not dest.read()
    summary=dict(engine='nle '+nle.__version__,maps=len(rows),goal_states=len(possible),
                 enumeration_n=len(enumeration),enumeration_stops=states,
                 exactly_one_sequence_per_goal=True,only_success='[goal, goal]',
                 command_n=len(commands),verified_step1_grids=len(commands)+len(enumeration),
                 step_budget=2,groups=groups,
                 sha256={p.name:sha(p) for p in (MAPS,COMMANDS,ALL,PATHS)})
    if verify:
        assert json.loads(CHECKS.read_bytes())==summary
    else:
        with CHECKS.open('x') as f:json.dump(summary,f,indent=2,sort_keys=True);f.write('\n')
    print('PASS','verify' if verify else 'generate',lab.canonical(summary),flush=True)


if __name__=='__main__':
    if not __debug__:raise SystemExit('Run with assertions enabled')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['generate','verify'])
    run(parser.parse_args().mode=='verify')
