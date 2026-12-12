"""Exploratory geometric DFS reference on the eight frozen two-level tasks.

Every candidate uses ONE ranking for all eight tasks and both levels. This
script never executes NetHack or a model. It uses long.tasks() and audits
every choice against the frozen fixed-policy logic of long.simulate().
Run python3 -B inputs/memory_null.py create or verify.
"""
from collections import Counter
from itertools import permutations
from pathlib import Path
from statistics import fmean, median
from unittest.mock import patch
import argparse
import json
import long
from lock import check, sha


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
REPORT = OUT / "memory_null.json"
DXY = {"north": (0,-1), "east": (1,0), "south": (0,1), "west": (-1,0)}


def find(g, mark):
    [p] = [(x,y) for y,r in enumerate(g) for x,c in enumerate(r) if c == mark]
    return p


def geometric(task, priority):
    top, bottom = task["grid"], task["lower_grid"]
    p = find(top, "@")
    down, below, goal = find(top, ">"), find(bottom, "<"), find(bottom, "G")
    depth = 1
    seen, stack = set(), []
    history = []

    def frame():
        board = [s.replace("@", ".") for s in (top if depth == 1 else bottom)]
        x,y = p
        board[y] = board[y][:x]+"@"+board[y][x+1:]
        return dict(grid=board, position=list(p), moved=True, depth=depth, done=depth == 2 and p == goal)

    initial = frame()
    for _ in range(task["budget"]):
        if depth == 2 and p == goal:
            break
        if depth == 1 and p == down:
            action = "down"
            p = below
            depth = 2
            seen.clear()
            stack.clear()
        else:
            board = top if depth == 1 else bottom
            seen.add(p)
            x,y = p
            for action in priority:
                dx,dy = DXY[action]
                new = u,v = (x+dx, y+dy)
                if 0 <= u < 9 and 0 <= v < 9 and board[v][u] != "#" and new not in seen:
                    stack.append(p)
                    p = new
                    break
            else:
                p = stack.pop()
                [action] = [a for a,(dx,dy) in DXY.items() if (x+dx,y+dy) == p]
        history.append(dict(action=action, **frame()))
    episode = dict(initial=initial, steps=history, depth=depth, success=history[-1]["done"])
    # The frozen DFS uses a direction stack; this geometric implementation
    # instead backtracks by stored coordinates. Check every decision, including
    # automatic descent, using only the saved geometric frames as input.
    with patch.object(long, "D", {d:DXY[d] for d in priority}):
        result = long.simulate(task, "fixed", None, None, {"episode":episode})
    assert result["bumps"] == 0 and result["down"] == (depth == 2)
    assert result["success"] == (depth == 2 and p == goal)
    return dict(id=task["id"], budget=task["budget"], actions=result["actions"], depth=depth,
                position=list(p), down=result["down"], success=result["success"],
                repeated=result["repeated"], steps=len(history))


def code(priority):
    return "".join(d[0].upper() for d in priority)


def stats(values):
    return dict(min=min(values), median=median(values), mean=fmean(values), max=max(values),
                histogram={str(v):n for v,n in sorted(Counter(values).items())})


def compute():
    boundary = check("long")
    assert DXY == long.D and tuple(long.D) == tuple(DXY)
    tasks = list(long.tasks())
    assert [t["id"] for t in tasks] == [f"t{j:02d}" for j in range(8)]
    schedules = []
    for priority in permutations(DXY):
        runs = [geometric(t, priority) for t in tasks]
        schedules.append(dict(order=code(priority), priority=list(priority),
            down=sum(r["down"] for r in runs), success=sum(r["success"] for r in runs),
            solved=[r["id"] for r in runs if r["success"]], tasks=runs))
    assert len(schedules) == len({s["order"] for s in schedules}) == 24
    return dict(
        scope="Exploratory offline geometry only. No NLE episodes or model calls added. One fixed global order across all tasks and floors.",
        interpretation="The orderings exhaust a finite reference set on the same eight tasks. They are neither independent experiments nor a randomization test.",
        long_lock_sha256=boundary, script_sha256=sha(Path(__file__)), task_n=len(tasks), order_n=len(schedules),
        baseline=code(long.D), success=stats([s["success"] for s in schedules]),
        down=stats([s["down"] for s in schedules]), orders=schedules)


def compare_fixed(report):
    # Optional consistency check once the distinct, live long-run file exists.
    # The exploratory report itself never depends on these outcomes.
    path = OUT / "long.jsonl"
    if not path.exists() or len(path.read_bytes().splitlines()) < 40:
        print("No completed native comparison file yet")
        return
    native = [r for r in map(json.loads,path.read_text().splitlines()) if r["arm"] == "fixed"]
    assert len(native) == 8
    base = next(s for s in report["orders"] if s["order"] == report["baseline"])
    for n,g in zip(native,base["tasks"],strict=True):
        assert n["task"]["id"] == g["id"] and n["task"]["budget"] == g["budget"]
        assert all(n[k] == g[k] for k in ("actions","success","down","repeated"))
        assert all(n["episode"][k] == g[k] for k in ("position","depth"))
    print("PASS offline reference matches all eight recorded fixed-policy native paths")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Use Python without -O")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["create","verify"])
    mode = p.parse_args().mode
    result = compute()
    data = json.dumps(result, sort_keys=True, indent=2)+"\n"
    if mode == "create":
        with REPORT.open("x") as dest:
            dest.write(data)
    else:
        assert REPORT.read_text() == data
        compare_fixed(result)
    print("PASS", mode, "success", result["success"], "down", result["down"])
    print("success by order", {s["order"]:s["success"] for s in result["orders"]})
