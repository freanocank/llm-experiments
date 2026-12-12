"""Independent, standard-library audit of single-floor NLE order/replay records.

No model, simulator, inference code, or routing implementation is imported.
Goal distances are recomputed by a reverse flood fill on each supplied map.
"""

from collections import Counter, deque
import hashlib
import json
from pathlib import Path


OUT = Path(__file__).resolve().parents[1] / "outputs"
ORDERS = OUT / "orders.jsonl"
EPISODES = OUT / "episodes.jsonl"
CHECKS = OUT / "replay_checks.json"
DIRECTIONS = {"north": (0, -1, "k"), "south": (0, 1, "j"),
              "east": (1, 0, "l"), "west": (-1, 0, "h")}
ARMS = {"oracle", "raw", "steer", "1p5b", "7b"}


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def digest(obj):
    return hashlib.sha256(json.dumps(obj, ensure_ascii=True, separators=(",", ":"),
                                     sort_keys=True).encode("ascii")).hexdigest()


def distances(grid):
    assert len(grid) == 9 and all(isinstance(row, str) and len(row) == 9 for row in grid)
    flat = "".join(grid)
    assert flat.count("@") == flat.count("G") == 1 and set(flat) <= set("#.@G")
    start, target = ((flat.index(s) % 9, flat.index(s) // 9) for s in "@G")
    d = {target: 0}
    q = deque([target])
    while q:
        x, y = q.popleft()
        for dx, dy, _ in DIRECTIONS.values():
            p = u, v = (x+dx, y+dy)
            if 0 <= u <= 8 and 0 <= v <= 8 and grid[v][u] != "#" and p not in d:
                d[p] = d[x,y] + 1
                q.append(p)
    assert start in d
    return start, target, d


def orders(path=ORDERS):
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    keys = {(r["id"], r["arm"]) for r in rows}
    ids = {r["id"] for r in rows}
    assert rows and len(keys) == len(rows)
    assert keys == {(i, arm) for i in ids for arm in ARMS}
    specs = {}
    for r in rows:
        case = r["id"]
        assert specs.setdefault(case, (r["grid"], r["seed"])) == (r["grid"], r["seed"])
        assert isinstance(r["actions"], list) and all(a in DIRECTIONS for a in r["actions"])
        assert type(r["seed"]) is int and r["seed"] > 0
        s, _, d = distances(r["grid"])
        assert len(r["actions"]) == d[s], (case, r["arm"], "step budget")
    return rows


def state(row, s, xy, start, target, key):
    assert s["depth"] == 1 and s["position"] == list(xy) and s["done"] is (xy == target)
    frames = s["frames"]
    assert frames and s["keys"] == key + " " * (len(frames)-1)
    assert all(f["misc"] == [0,0,1] and not f["terminal"] for f in frames[:-1])
    final = frames[-1]
    assert final["normal"] and not final["terminal"] and final["misc"] == [0,0,0]
    assert digest(final) == s["hash"] and len(final["screen_sha256"]) == 64
    assert s["messages"] == [f["message"] for f in frames if f["message"]]
    assert s["message"] == "\n".join(s["messages"])
    b = final["blstats"]
    assert s["hp"] == b[10] > 0 and s["moves"] == b[20]
    assert b[12] == 1 and b[23:25] == [0,1]
    assert s["native_position"] == b[:2] == [35 + xy[0], 6 + xy[1]]
    native = s["native_grid"]
    assert len(native) == len(s["grid"]) == 9 and all(len(line) == 9 for line in native + s["grid"])
    for y, line in enumerate(row["grid"]):
        for x, ch in enumerate(line):
            point = x, y
            actual = native[y][x]
            if point == xy:
                assert actual == "@" and ch != "#"
                visible = "@"
            elif point == start:
                assert actual == "<"
                visible = "."
            elif ch == "#":
                assert actual in " -|"
                visible = "#"
            else:
                assert actual == "."
                visible = ch
            assert s["grid"][y][x] == visible


def inspect(row, ep):
    for name in ("id", "arm", "seed", "actions"):
        assert row[name] == ep[name]
    assert ep["display_seed"] == row["seed"] + 1000000
    assert ep["origin"] == [35,6] and ep["depth"] == ep["target_depth"] == 1
    grid = row["grid"]
    start, goal, d = distances(grid)
    assert ep["target"] == list(goal)
    state(row, ep["initial"], start, start, goal, "")
    assert len(ep["steps"]) == len(row["actions"]) == d[start]
    p = start
    optimal = False
    for j, (action, step) in enumerate(zip(row["actions"], ep["steps"], strict=True)):
        dx, dy, key = DIRECTIONS[action]
        q = x, y = p[0]+dx, p[1]+dy
        if not (0 <= x < 9 and 0 <= y < 9) or grid[y][x] == "#":
            q = p
        assert step["key"] == key and step["action"] == action
        assert step["from_position"] == list(p) and step["from_depth"] == 1 and step["moved"] is (p != q)
        if j == 0:
            optimal = d[q] == d[p]-1
        else:
            assert d[q] == d[p]-1, (row["id"],row["arm"],j,"non-shortest scripted continuation")
        state(row, step, q, start, goal, key)
        p = q
    assert ep["success"] is ep["done"] is (p == goal) is optimal
    assert ep["reason"] == ("goal" if p == goal else "budget")
    assert ep["position"] == list(p)
    for k in ("hash", "grid"):
        assert ep[k] == ep["steps"][-1][k]
    if ep["arm"] == "oracle":
        assert optimal


def summary(rows, path=EPISODES, source=ORDERS):
    groups = {arm:Counter() for arm in sorted(ARMS)}
    cases = {}
    with path.open() as data:
        for row, line in zip(rows, data, strict=True):
            ep = json.loads(line)
            inspect(row, ep)
            case = (ep["initial"]["hash"], ep["source_sha256"], ep["archive_sha256"])
            assert cases.setdefault(ep["id"], case) == case
            g = groups[ep["arm"]]
            g.update(n=1, success=int(ep["success"]), first_blocked=int(not ep["steps"][0]["moved"]),
                     actions=len(ep["steps"]), extra_more=sum(len(s["frames"])-1 for s in [ep["initial"], *ep["steps"]]))
    return dict(nle="1.3.0", maps_or_cases=len(cases), episodes=len(rows), groups=groups,
                generation_replays_per_order=2,
                definition="One proposed first action then scripted shortest-path continuation at the optimal budget. Oracle follows a shortest path throughout.",
                orders_sha256=sha(source), episodes_sha256=sha(path))


def check_cases(rows):
    cases = [json.loads(s) for s in (OUT / "cases.jsonl").read_text().splitlines()]
    test = {c["id"]: c for c in cases if c["split"] == "test"}
    assert len(test) == 192 and {r["id"] for r in rows} == set(test)
    assert len({c["family"] for c in test.values()}) == 32
    for row in rows:
        c = test[row["id"]]
        assert row["grid"] == c["grid"] and row["seed"] == c["seed"]
        start, _, distance = distances(row["grid"])
        opt = []
        for key, (dx, dy, _) in DIRECTIONS.items():
            p = (start[0]+dx, start[1]+dy)
            if distance.get(p) == distance[start]-1:
                opt.append(key)
        assert opt == [c["optimal"]] and distance[start] == len(c["route"])


def verify():
    rows = orders()
    check_cases(rows)
    result = summary(rows)
    assert result == json.loads(CHECKS.read_bytes())
    print("PASS offline", json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run Python with assertions enabled")
    verify()
