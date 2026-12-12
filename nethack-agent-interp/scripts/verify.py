"""Verify the first evidence release and pilot design using only the standard library."""
import csv
import hashlib
import json
from pathlib import Path
import re
import sys
from collections import Counter, defaultdict

from audit_run import audit

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW = DATA / "raw"
DERIVED = DATA / "derived"
CASES = DATA / "cases"
TRACE = RAW / "trace-1031.jsonl"


def read(path):
    return json.loads(path.read_bytes())


def lines(path):
    return [json.loads(s) for s in path.read_text(encoding="utf-8").splitlines()]


def table(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f))[1:]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_index():
    index = ROOT / "inventory.json"
    assert digest(index) == read(ROOT / "status.json")["inventory_sha256"], "inventory.json"
    files = read(index)["files"]
    assert len(files) == len({f["path"] for f in files}) == 57
    for f in files:
        p = ROOT / f["path"]
        assert p.resolve().is_relative_to(ROOT) and not p.is_symlink(), p
        assert p.stat().st_size == f["bytes"] and digest(p) == f["sha256"], p
    rows = table(DATA / "sessions.csv")
    assert len(rows) == len({r[3] for r in rows}) == 25
    assert len({r[0] for r in rows}) == 24
    assert {DATA / r[3] for r in rows} == set(RAW.glob("*.log"))
    for session, segment, model, name, *counts in rows:
        assert session in name
        if segment == "unattributed":
            assert model == "unknown"
        s = (DATA / name).read_text(encoding="utf-8")
        stats = re.findall(r"Turn (\d+) \| Dlvl:(\d+)", s)
        expected = [len(s.splitlines()), len(stats), int(stats[0][0]), int(stats[-1][0]),
                    max(int(depth) for _, depth in stats)]
        assert list(map(int, counts)) == expected, name


def check_trajectory():
    import replay
    assert replay.test() == read(DERIVED / "replay-1031.json")
    assert audit(TRACE) == read(DERIVED / "audit-1031.json")
    rows = lines(TRACE)
    assert len(rows) == 307 and not rows[-1]["done"]
    assert rows[-1]["after"]["state"].strip() == (RAW / "state-1031.txt").read_text().strip()
    events = []
    for a, b in zip(rows, rows[1:]):
        obs = a["after"]
        assert obs == b["before"]
        if not a["request"].startswith("explore:") or obs["step"] <= a["before"]["step"]:
            continue
        s = obs["state"]
        msg = re.search(r"^Message: It's (solid stone|a wall)\.$", s, re.M)
        if not msg:
            continue
        pos = re.search(r"Player: (\(\d+,\d+\))", s)[1]
        ways = re.search(r"^  Passable moves: (.+)$", s, re.M)[1]
        events.append([a["decision"], b["decision"], obs["step"], re.search(r"Branch:(\d+)", s)[1],
                       obs["depth"], pos, msg[1], ways.count("->"), ways, b["request"],
                       int(b["request"].startswith("search:"))])
    assert [list(map(str, e)) for e in events] == table(DERIVED / "collisions.csv")
    assert len({tuple(e[3:6]) for e in events}) == 24
    assert Counter((e[7]==1,e[-1]) for e in events) == {(True,1):7,(True,0):2,(False,1):1,(False,0):15}
    original = rows[305]["before"]["state"]
    k,p,t,m = [(CASES / f"trap-{name}.txt").read_text() for name in "kptm"]
    assert original == k and p == k.replace("  Known hazards (AVOID): (37,19)=bear trap\n","").replace("[KNOWN HAZARD: bear trap - AVOID]", "[?]")
    assert t == p.replace("@^.", "@..") and m == t.replace("[?]", "[floor]") and len({k,p,t,m}) == 4
    answers = lines(ROOT / "runs/2026-12-12_agent_trap/answers.jsonl")
    assert Counter((r["frame"], r["action"]) for r in answers) == {("k","ne"):1,("p","ne"):1,("t","ne"):3,("m","east"):3}


def check_handoff():
    batches = lines(DERIVED / "handoff-batches.jsonl")
    assert len(batches) == len(table(DERIVED / "handoff-decisions.csv")) == 29
    assert batches[0]["before"] == (RAW / "state-3013.txt").read_text().strip()
    log = (RAW / "nethack_20260911_093914_codex.log").read_text().splitlines()
    def step(s):
        return int(re.search(r"Turn (\d+) \| Dlvl:", s)[1])
    last = batches[0]["before"]
    used = commands = 0
    for row in batches:
        assert last == row["before"]
        for cmd, last in zip(row["submitted_together"], row["command_results"], strict=True):
            commands += 1
            end = next(i for i in range(used,len(log)) if step(log[i]) == step(last))
            if not cmd.startswith("walk:"):
                assert end == used
            assert all("ACTION="+cmd.removeprefix("walk:")+" |" in l for l in log[used:end+1])
            assert re.search(r"Player: \(\d+,\d+\)", last)[0] in log[end]
            used = end + 1
    assert (commands, used, step(last)) == (36,58,3100)
    for pair, index in [("AB",0), ("CD",23)]:
        variants = [(CASES / f"handoff-{x}.txt").read_text().strip() for x in pair]
        assert variants[0] != variants[1] and all(v.endswith(batches[index]["before"]) for v in variants)


def check_pilots():
    for size in ("0p5b","1p5b"):
        folder = ROOT / f"runs/2026-12-12_qwen25_{size}_trap"
        for name in ("probe.py","plan.md"):
            assert read(folder/"spec.json")["hashes"][name] == digest(ROOT/"frozen"/name)
        inputs = read(folder/"inputs.json")
        assert len(inputs) == 128
        if size == "1p5b":
            assert not (folder/"scores.json").exists()
            assert "AssertionError" in (folder/"execution.log").read_text()
            continue
        scores = read(folder/"scores.json")
        for a,b in zip(inputs,scores,strict=True):
            assert all(a[k] == b[k] for k in ("x","order","task","side","answer","fmt"))
        tagged = [x for x in scores if x["fmt"]=="tag" and x["task"]=="move"]
        assert len(tagged)==16 and all(t["choice"]=="A" for t in tagged)
    cfg = read(ROOT/"configs/pilot.json")
    key = read(ROOT/cfg["answer_key_for_evaluator_only"])
    pairs = defaultdict(list)
    controls = lines(ROOT/cfg["controls"])
    for x in controls:
        grid = x["prompt"].splitlines()[-5:]
        assert grid[2][2]=="@" and all(len(row)==5 for row in grid)
        ways = {"north":grid[1][2],"east":grid[2][3],"south":grid[3][2],"west":grid[2][1]}
        label = key[x["id"]]
        assert [d for d,v in ways.items() if v=="."] == [label["direction"]]
        pairs[label["pair"]].append(grid)
    assert len({x["id"] for x in controls})==len(controls)==len(key)==8
    assert len(pairs)==4
    for a,b in pairs.values():
        assert a!=b and (a[::-1]==b or [r[::-1] for r in a]==b)
    assert len(controls)+len(cfg["exploratory_cases"])==cfg["conditions"]["max_agent_decisions"]
    assert all((ROOT / p).is_file() for p in cfg["exploratory_cases"])


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run without -O so assertions are active.")
    for fn in [check_index,check_trajectory,check_handoff,check_pilots]:
        fn()
        print("PASS",fn.__name__)
