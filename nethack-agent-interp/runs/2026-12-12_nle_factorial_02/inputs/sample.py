"""Select and verify cross-shaped NLE starts, without any language model.

Run in NLE 1.3.0 with Python 3.13: python -B inputs/sample.py generate
Then use python -B inputs/sample.py verify to repeat the full selection.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import time
import nle
import nle_lab as lab

BASE=Path(__file__).resolve().parents[1]
OUT=BASE/'outputs'
PRIOR=BASE.parent/'2026-12-12_nle_causal_01'/'outputs'
SOURCE=('fixtures.jsonl','adjacent_maps.jsonl')
SPLITS=(('dev','d',1010010,12),('test','t',1110010,48))
DIRS=('north','east','south','west')
MAPS=OUT/'maps.jsonl'
REJECTED=OUT/'sample_exclusions.jsonl'


def raw_crop(screen,start):
    x,y=start
    return [''.join(lab.at(screen,[a,b]) for a in range(x-4,x+5)) for b in range(y-4,y+5)]


def keys(screen,start):
    raw=raw_crop(screen,start)
    return lab.digest(screen),lab.digest(raw),lab.digest([line.replace(' ','?') for line in raw])


def old_keys():
    unique=[set() for _ in range(3)]
    for name in SOURCE:
        for line in (PRIOR/name).read_text().splitlines():
            old=json.loads(line)
            assert lab.digest(old['initial'])==old['hash']
            for used,key in zip(unique,keys(old['initial']['chars'],old['start']),strict=True):
                used.add(key)
    return unique


def inspect(env,seed,split,ident,seen):
    s=lab.snapshot(env,lab.start_game(env,seed))
    p=s['blstats'][:2]
    chars=s['chars']
    why=[]
    if lab.prompt(s) or s['blstats'][10]<=0 or lab.at(chars,p)!='@':
        why.append('not_ready')
    if sum(line.count('@') for line in chars)!=1 or any('G' in line for line in chars):
        why.append('ambiguous_marker')
    for d in DIRS:
        if not all(lab.at(chars,lab.move(p,d,j))=='.' for j in (1,2)):
            why.append(d+'_not_two_floors')
    fingerprints=keys(chars,p)
    for used,k,label in zip(seen,fingerprints,('duplicate_full','duplicate_raw_crop','duplicate_display_crop'),strict=True):
        if k in used:why.append(label)
    excluded=dict(seed=seed,split=split,slot=ident,hash=lab.digest(s),map_sha256=fingerprints[0],
                  crop_sha256=fingerprints[1],display_sha256=fingerprints[2],reasons=why,dynamic=False)
    if why:return None,excluded
    excluded['dynamic']=True
    targets={d:lab.move(p,d,2) for d in DIRS}
    grids={d:lab.view(chars,p,targets[d],p) for d in DIRS}
    clean=[line.replace(' ','?') for line in raw_crop(chars,p)]
    row=dict(id=ident,seed=seed,split=split,start=p,initial=s,hash=lab.digest(s),
             grids=grids,targets=targets,routes={})
    for d in DIRS:
        assert [line.replace('G','.') for line in grids[d]]==clean
        case=dict(id=ident,seed=seed,start=p,hash=row['hash'],grid=grids[d],target=targets[d])
        result=lab.replay(env,case,[d,d])
        row['routes'][d]=result
        if (result['reason']!='goal' or len(result['steps'])!=2 or
            any(t['position']!=lab.move(p,d,i) or not t['moved'] or lab.prompt(t)
                for i,t in enumerate(result['steps'],1))):
            why.append(d+'_engine_path_failed')
    if why:return None,excluded
    for used,k in zip(seen,fingerprints,strict=True):used.add(k)
    return row,None


def run(verify):
    assert nle.__version__=='1.3.0'
    seen=old_keys()
    t0=time.monotonic()
    print('Initial excluded unique keys',list(map(len,seen)),flush=True)
    if not verify:assert not MAPS.exists() and not REJECTED.exists()
    mode='rb' if verify else 'xb'
    def handle(dest,item):
        line=(lab.canonical(item)+'\n').encode('ascii')
        if verify:
            assert dest.readline()==line,(dest.name,item['seed'])
        else:
            dest.write(line)
    with lab.isolated() as env, MAPS.open(mode) as accepted, REJECTED.open(mode) as rejected:
        for split,prefix,first,size in SPLITS:
            seed=first
            failures=Counter()
            for idx in range(size):
                ident=prefix+str(idx).zfill(2)
                while True:
                    assert seed<first+90000,'seed budget exceeded'
                    row,excl=inspect(env,seed,split,ident,seen)
                    seed+=1
                    if row is not None:break
                    failures.update(excl['reasons'])
                    handle(rejected,excl)
                handle(accepted,row)
                if (idx+1)%4==0:
                    accepted.flush()
                    rejected.flush()
                    print('reverified' if verify else 'generated',ident,'tried',seed-first,'elapsed',round(time.monotonic()-t0,2),flush=True)
            print(split,'included',size,'excluded',seed-first-size,'last seed',seed-1,
                  'nonexclusive reasons',dict(failures),flush=True)
        if verify:assert not accepted.read() and not rejected.read()


if __name__=='__main__':
    if not __debug__:raise SystemExit('Use Python without -O')
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['generate','verify'])
    run(p.parse_args().mode=='verify')
