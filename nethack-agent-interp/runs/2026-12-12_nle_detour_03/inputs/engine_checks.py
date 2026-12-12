"""Untrained, hand-written unit fixtures only. Read-only checks. No model calls.

Run under the NLE 1.3.0 venv with python -B inputs/engine_checks.py.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path
from engine import Game, KEYS, HD, sha, fingerprint, nle, OPTIONS, PLAYER


# Every fixture below is external to the study's held-out map generator.
SINGLE = [
    "#########",
    "#@.#...G#",
    "##.#.####",
    "#....#..#",
    "#.##.#..#",
    "#.##.##.#",
    "#...#...#",
    "#.......#",
    "#########",
]
UPPER = [
    "@.>......",
    "##.#####.",
    "#...#....",
    ".##.#.###",
    "..#.#.#..",
    ".##.#.##.",
    "..#...#..",
    ".##.##...",
    "....#...#",
]
LOWER = [
    "#########",
    "#..#....#",
    "##.....##",
    "#.###...#",
    "#...<.G.#",
    "#.###...#",
    "#......##",
    "#.##....#",
    "#########",
]
EDGE = ["#########"] * 8 + ["#######G@"]
ISOLATED = ["@#G######", "#.#######"] + ["#########"] * 7


def query(grid, seed, actions, lower_grid=None):
    return dict(grid=grid, seed=seed, actions=actions.split(), lower_grid=lower_grid)


def native_rows(q):
    with Game(q["grid"], q["seed"], q["lower_grid"]) as game:
        first = game.replay(q["actions"])
        again = game.replay(q["actions"])
        assert first == again
        assert game.initial == first["initial"]
        assert game.initial["grid"] == q["grid"]
        assert game.initial["position"] == [q["grid"][game.initial["position"][1]].index("@"),
                                            next(y for y,row in enumerate(q["grid"]) if "@" in row)]
        for k, step in enumerate(first["steps"]):
            assert step["action"] == q["actions"][k]
            assert step["key"] == KEYS[q["actions"][k]]
            assert step["keys"] == step["key"] + " "*(len(step["frames"])-1)
            assert all(v["misc"] == [0,0,1] for v in step["frames"][:-1])
            end = step["frames"][-1]
            assert end["misc"] == [0,0,0] and end["normal"] and not end["terminal"]
            assert end["blstats"][:2] == step["native_position"]
            assert end["blstats"][12] == step["depth"] == end["blstats"][24]
            assert end["blstats"][23] == 0 and step["hash"] == fingerprint(end)
            x,y = step["position"]
            assert end["blstats"][:2] == [x + first["origin"][0], y + first["origin"][1]]
            assert step["grid"][y][x] == step["native_grid"][y][x] == "@"
        return first


def main():
    cases = [
        query(SINGLE, 3, "north down east east south south east east north north east east east west"),
        query(UPPER, 1, "east east down up down south north east east", LOWER),
        query(UPPER, 1, "down east east down down east", LOWER),
        query(EDGE, 2, "east south west"),
        query(ISOLATED, 5, "north east south west"),
        query(SINGLE, 3, ""),
    ]
    runs = [native_rows(q) for q in cases]
    single, both, short, edge, trapped, zero = runs
    assert single["success"] and len(single["steps"]) == 13
    assert [s["moved"] for s in single["steps"][:4]] == [False, False, True, False]
    assert [s["position"] for s in single["steps"]] == [
        [1,1],[1,1],[2,1],[2,1],[2,2],[2,3],[3,3],[4,3],[4,2],[4,1],[5,1],[6,1],[7,1]]
    assert both["success"] and both["position"] == [6,4]
    assert [s["depth"] for s in both["steps"]] == [1,1,2,1,2,2,2,2,2]
    assert [s["position"] for s in both["steps"][2:5]] == [[4,4],[2,0],[4,4]]
    assert both["steps"][7]["grid"][4][4] == "<"
    assert both["steps"][0]["grid"][0][0] == "." and both["steps"][0]["native_grid"][0][0] == "<"
    assert not short["success"] and short["depth"] == 2 and short["position"] == [5,4]
    assert short["steps"][4]["moved"] is False
    assert edge["success"] and [s["moved"] for s in edge["steps"]] == [False,False,True]
    assert not trapped["success"] and not any(s["moved"] for s in trapped["steps"])
    assert not zero["done"] and zero["steps"] == []
    # Rerun in an independent process. Compare all saved fields and ensure a
    # malformed command cannot silently become an invented player action.
    script = Path(__file__).resolve().with_name("engine.py")
    with tempfile.TemporaryDirectory(prefix="detour-checks-") as td:
        batch = [cases[0], {**cases[0], "actions": ["diagonal"]}, *cases[1:]]
        result = subprocess.run([sys.executable, "-B", str(script), "serve"], cwd=td,
                                input="".join(json.dumps(q)+"\n" for q in batch),
                                text=True, capture_output=True, timeout=60, check=True)
        assert not result.stderr and not list(Path(td).iterdir())
        replies = [json.loads(s) for s in result.stdout.splitlines()]
        assert replies.pop(1)["error"] == "ValueError"
        assert replies == runs
    print(json.dumps(dict(status="PASS", engine="NLE "+nle.__version__, fixtures=len(runs),
        cases_sha256=fingerprint(cases), results_sha256=fingerprint(runs),
        same_session_stair_depths=[1]+[s["depth"] for s in both["steps"] if s["action"] in ("up","down")],
        stair_keys=[s["keys"] for s in both["steps"] if s["action"] in ("up","down")],
        player=PLAYER, options=OPTIONS, spawn_monsters=False, fix_moon_phase=True,
        native_sources={name:sha((HD/name).read_bytes()) for name in
                        ("nhdat","dat/dungeon.def","lev_comp","dgn_comp","dlb")}),
        sort_keys=True, indent=2))


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Use Python without -O")
    main()
