"""Seeded NLE subtask. No IPC, online API, model, oracle-map access or live session.

Generate once with "generate". "verify" restarts the entire selection in a
new process and checks all accepted and rejected seeds. "serve" accepts one
{"id": "t00", "actions": ["east"]} per stdin line and returns a JSON object.
"""
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
import argparse
import hashlib
import json
import os
import sys
import tempfile

import nle
from nle import nethack

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
FILES = ("fixtures.jsonl", "exclusions.jsonl", "engine_checks.json")
SPLITS = (("dev", "d", 710010, 8), ("test", "t", 810010, 64))
OPTIONS = dict(playername="Agent-val-dwa-law-fem", ttyrec=None, fix_moon_phase=True,
               spawn_monsters=False, observation_keys=("chars", "blstats", "message", "misc"))
DELTA = {"north": (0,-1), "east": (1,0), "south": (0,1), "west": (-1,0)}
KEYS = dict(zip(DELTA, "kljh", strict=True))
OPPOSITE = dict(north="south", south="north", east="west", west="east")


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def digest(data):
    return hashlib.sha256(canonical(data).encode("ascii")).hexdigest()


def require(test, message):
    if not test:
        raise RuntimeError(message)


@contextmanager
def isolated():
    # Run NetHack from a private temporary cwd, without recording ttyrec files.
    old = Path.cwd()
    with tempfile.TemporaryDirectory(prefix="nle-lab-") as path:
        os.chdir(path)
        try:
            env = nethack.Nethack(**OPTIONS)
            try:
                yield env
            finally:
                env.close()
        finally:
            os.chdir(old)


def start_game(env, seed):
    env.set_initial_seeds(seed, seed+1000000, False)
    obs = env.reset()
    require(tuple(env.get_current_seeds()[:3]) == (seed, seed+1000000,False), "seed changed")
    return obs


def move(p, d, n=1):
    return [p[0]+DELTA[d][0]*n,p[1]+DELTA[d][1]*n]


def at(screen, p):
    x,y=p
    return screen[y][x] if 0<=x<79 and 0<=y<21 else " "


def view(screen, anchor, target, player):
    # Use only visible NLE chars. No glyph-derived hidden entity or terrain data.
    def symbol(x,y):
        p=[x,y]
        if p==player: return "@"
        if p==target: return "G"
        c=at(screen,p)
        return "?" if c==" " else c
    return ["".join(symbol(x,y) for x in range(anchor[0]-4,anchor[0]+5))
            for y in range(anchor[1]-4,anchor[1]+5)]


def snapshot(env, obs):
    chars,stats,msg,misc=obs
    require(chars.shape==(21,79), "NLE dimensions")
    return dict(chars=[row.tobytes().decode("latin1") for row in chars],
                blstats=stats.tolist(), message=msg.tobytes().split(b"\0",1)[0].decode("latin1"),
                misc=misc.tolist(), normal=bool(env.in_normal_game()))


def prompt(s):
    return not s["normal"] or any(s["misc"])


def begin(env, row):
    s=snapshot(env,start_game(env,row["seed"]))
    require(digest(s)==row["hash"], "reset diverged for "+row["id"])
    return s


def step(env,row,old,action):
    obs, terminal=env.step(ord(KEYS[action]))
    s=snapshot(env,obs)
    pos=s["blstats"][:2]
    if terminal: status="terminal"
    elif prompt(s): status="prompt"
    elif pos==row["target"]: status="goal"
    else: status="active"
    s.update(position=pos, hp=s["blstats"][10], moves=s["blstats"][20],
             grid=view(s["chars"],row["start"],row["target"],pos),
             hash=digest(s), moved=(pos!=old), from_xy=old, action=action,
             key=KEYS[action], status=status)
    # The 21x79 array is archived at reset. Per step retain its SHA-256 and
    # model-facing crop, not the large array, to keep long replay logs small.
    s["chars_sha256"]=digest(s.pop("chars"))
    return s


def replay(env,row,actions):
    require(isinstance(actions,list) and len(actions)<=5 and all(a in DELTA for a in actions),
            "Expected a list of up to five cardinal direction strings")
    initial=begin(env,row)
    pos=initial["blstats"][:2]
    history=[]
    reason="active"
    for action in actions:
        s=step(env,row,pos,action)
        history.append(s)
        pos=s["position"]
        reason=s["status"]
        if reason!="active":break
    if len(history)==5 and reason=="active":reason="budget"
    return dict(id=row["id"],seed=row["seed"], grid=history[-1]["grid"] if history else row["grid"],
                position=pos,target=row["target"],done=reason!="active",reason=reason,
                steps=history,hash=history[-1]["hash"] if history else row["hash"])


def candidate(env, seed, split, ident, goal_dir,seen_map,seen_grid):
    s=snapshot(env,start_game(env,seed))
    start=s["blstats"][:2]
    target=move(start,goal_dir,3)
    wrong=OPPOSITE[goal_dir]
    grid=view(s["chars"],start,target,start)
    map_hash=digest(s["chars"])
    grid_hash=digest(grid)
    # Report all static exclusions and specify which dynamic checks were run.
    reasons=[]
    if prompt(s) or s["blstats"][10]<=0 or at(s["chars"],start)!="@":reasons.append("not_ready")
    if not all(at(s["chars"],move(start,goal_dir,k))=="." for k in [1,2,3]):
        reasons.append("path_not_three_visible_floors")
    if at(s["chars"],move(start,wrong))!=".":reasons.append("opposite_not_floor")
    if map_hash in seen_map:reasons.append("duplicate_full_view")
    if grid_hash in seen_grid:reasons.append("duplicate_crop")
    if sum(line.count("@") for line in grid)!=1 or sum(line.count("G") for line in grid)!=1:
        reasons.append("ambiguous_marker")
    record=dict(seed=seed,split=split,slot=ident,goal_dir=goal_dir,hash=digest(s),
                map_sha256=map_hash,grid_sha256=grid_hash,reasons=reasons,dynamic=False)
    if reasons:return None,record
    record["dynamic"]=True
    row=dict(id=ident,split=split,seed=seed,goal_dir=goal_dir,wrong_dir=wrong,start=start,
             target=target,grid=grid,hash=digest(s),initial=s,map_sha256=map_hash,grid_sha256=grid_hash)
    straight=replay(env,row,[goal_dir]*3)
    reverse=replay(env,row,[wrong])
    if straight["reason"]!="goal" or len(straight["steps"])!=3 or any(
            t["position"]!=move(start,goal_dir,i) for i,t in enumerate(straight["steps"],1)):
        reasons.append("failed_engine_path")
    if reverse["reason"]!="active" or reverse["position"]!=move(start,wrong):
        reasons.append("failed_engine_opposite")
    if reasons:return None,record
    row["route_reference"]={name:dict(hash=result["hash"],position=result["position"],
                                    reason=result["reason"],step_hashes=[t["hash"] for t in result["steps"]])
                            for name,result in (("straight",straight),("opposite",reverse))}
    return row,None


def select(env, splits=SPLITS):
    seen_map,seen_grid=set(),set()
    fixtures,exclusions=[],[]
    for split,prefix,first,n in splits:
        seed=first
        for slot in range(n):
            goal_dir=list(DELTA)[slot%4]
            ident=prefix+str(slot).zfill(2)
            while True:
                require(seed<first+50000, "seed cap")
                row,excl=candidate(env,seed,split,ident,goal_dir,seen_map,seen_grid)
                seed+=1
                if row is not None:break
                exclusions.append(excl)
            fixtures.append(row)
            seen_map.add(row["map_sha256"])
            seen_grid.add(row["grid_sha256"])
    return fixtures,exclusions


def lines(rows):
    return "".join(canonical(x)+"\n" for x in rows).encode("ascii")


def generate():
    require(not any((OUT/n).exists() for n in FILES), "immutable outputs already exist")
    with isolated() as e:
        rows,excluded=select(e)
    with isolated() as e:
        replayed,rejected=select(e)
    require((rows,excluded)==(replayed,rejected), "selection not deterministic")
    checks=dict(nle=nle.__version__,config=OPTIONS,coordinates="zero-based x,y on 79x21 chars",
                core_seeds="See splits. Stream in ascending order. Alternate N, E, S, W on acceptance.",
                disp_seed_offset=1000000,reseed=False,lgen=None,
                hash_basis="SHA-256 of canonical sorted compact ASCII JSON of chars, blstats, message, misc and normal",
                splits={},selection_replays=2,reset_matches=len(rows)*2*2,
                no_repeated_full_map=len(set(x["map_sha256"] for x in rows))==len(rows),
                no_repeated_grid=len(set(x["grid_sha256"] for x in rows))==len(rows),
                file_sha256={})
    for split,_,first,count in SPLITS:
        group=[x for x in rows if x["split"]==split]
        discarded=[x for x in excluded if x["split"]==split]
        checks["splits"][split]=dict(first_seed=first,last_seed=group[-1]["seed"],
            n=count,excluded=len(discarded),accepted_directions=Counter(x["goal_dir"] for x in group),
            exclusions_nonexclusive=Counter(k for x in discarded for k in x["reasons"]))
    for filename,data in zip(FILES[:2],(rows,excluded),strict=True):
        raw=lines(data)
        checks["file_sha256"][filename]=hashlib.sha256(raw).hexdigest()
        with (OUT/filename).open("xb") as f:f.write(raw)
    with (OUT/FILES[-1]).open("x") as f:json.dump(checks,f,ensure_ascii=False,indent=2);f.write("\n")
    print(canonical(checks["splits"]))


def verify():
    with isolated() as e:
        fixtures,excluded=select(e)
    meta=json.loads((OUT/FILES[-1]).read_bytes())
    require(nle.__version__==meta["nle"],"NLE version mismatch")
    for filename,data in zip(FILES[:2],(fixtures,excluded),strict=True):
        raw=lines(data)
        require((OUT/filename).read_bytes()==raw and hashlib.sha256(raw).hexdigest()==meta["file_sha256"][filename],filename)
    print("PASS",len(fixtures),"fixtures and",len(excluded),"excluded initializations reproduced")


def serve():
    rows={r["id"]:r for r in map(json.loads,(OUT/FILES[0]).read_text().splitlines())}
    require(len(rows)==sum(x[3] for x in SPLITS),"fixture count")
    with isolated() as env:
        for line in sys.stdin:
            query=json.loads(line)
            res=replay(env,rows[query["id"]],query["actions"])
            print(canonical(res),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=["generate","verify","serve"])
    mode=parser.parse_args().mode
    require(nle.__version__=="1.3.0","expected NLE 1.3.0")
    {"generate":generate,"verify":verify,"serve":serve}[mode]()
