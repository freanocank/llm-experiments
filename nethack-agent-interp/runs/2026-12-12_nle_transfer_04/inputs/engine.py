"""Isolated, deterministic NetHack navigation with native optional stairs.

With NLE 1.3.0 use "python -B inputs/engine.py serve". Give one JSON object
{grid, seed, lower_grid?, actions} per line. One result per line, including
the complete initial view and every attempted move. Coordinates are [x,y],
origin top left. Depth and game turn are native blstats fields. G is an
external goal overlay; it has no effect on NetHack. See engine_checks.py
for standalone examples. No model, IPC or external service is used here.
"""

import argparse
from contextlib import ExitStack
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import nle
from nle import nethack
from nle.nethack.nethack import HACKDIR, NETHACKOPTIONS

HD = Path(HACKDIR)
KEYS = dict(north="k", east="l", south="j", west="h", down=">", up="<")
DELTA = dict(north=(0, -1), east=(1, 0), south=(0, 1), west=(-1, 0))
# NetHack centers an 11x11 map (our 9x9 interior plus a blocking rim) here.
ORIGIN = (35, 6)
PLAYER = "Agent-val-dwa-law-fem"
OPTIONS = NETHACKOPTIONS + ("pettype:none",)


def check(test, message):
    if not test:
        raise ValueError(message)


def encode(obj):
    return json.dumps(obj, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(obj):
    return sha(encode(obj).encode("ascii"))


def cells(grid, markers):
    check(isinstance(grid, (list, tuple)) and len(grid) == 9 and
          all(isinstance(r, str) and len(r) == 9 for r in grid), "Expected a 9x9 grid")
    flat = "".join(grid)
    check(set(flat) <= set(".#" + markers) and all(flat.count(m) == 1 for m in markers),
          f"Each of {markers} required exactly once, other symbols must be . or #")
    return {m: [flat.index(m) % 9, flat.index(m) // 9] for m in markers}


def describe(grid, depth, symbols):
    # '#' in NetHack's own .des grammar would mean a passable corridor.
    # '-' is a wall, automatically joined/oriented by the native compiler.
    walls = ["-" * 11]
    for row in grid:
        walls.append("-" + "".join("-" if c == "#" else "." for c in row) + "-")
    walls.append("-" * 11)
    lines = [f'MAZE:"detour{depth}",\' \'', "FLAGS:noteleport,hardfloor,premapped,solidify",
             "GEOMETRY:center,center", "MAP", *walls, "ENDMAP"]
    if depth == 1:
        x, y = symbols["@"]
        loc = f"{x+1},{y+1}"
        lines.append(f"BRANCH:({loc},{loc}),(0,0,0,0)")
    for symbol, direction in ((">", "down"), ("<", "up")):
        if symbol in symbols:
            x, y = symbols[symbol]
            lines.append(f"STAIR:({x+1},{y+1}),{direction}")
    lines.extend(['REGION:(00,00,10,10),lit,"ordinary"',
                  "NON_DIGGABLE:(00,00,10,10)", "NON_PASSWALL:(00,00,10,10)"])
    return "\n".join(lines) + "\n"


@lru_cache(maxsize=2)
def dungeon(depths):
    # Keep the standard dungeon graph and place special levels at fixed depths.
    # The ordinary random Mines entrance must not land on our second level.
    definition = (HD / "dat/dungeon.def").read_text()
    entries = [f'LEVEL: "detour{j}" "none" @ ({j}, 0)' for j in range(1, depths+1)]
    entries.append('BRANCH: "The Gnomish Mines" @ (3, 2)')
    definition, count = re.subn(r'(?m)^BRANCH:\s+"The Gnomish Mines" @ \(2, 3\)\s*$',
                                "\n".join(entries), definition)
    check(count == 1, "Unrecognized NLE dungeon definition")
    with tempfile.TemporaryDirectory(prefix="detour-dgn-") as wd:
        data = run_compiler("dgn_comp", [], wd, definition.encode("ascii"))
    check(data and b"detour1" in data, "Missing compiled dungeon")
    return data


def run_compiler(program, args, cwd, payload=b""):
    p = subprocess.run([str(HD / program), *args], cwd=cwd, input=payload,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    check(p.returncode == 0 and not p.stderr,
          f"{program} failed with status {p.returncode}: {p.stderr[:512]!r}")
    return p.stdout


@lru_cache(maxsize=48)
def compile_archive(source, depths):
    # Cache immutable compiled bytes, never environment state or any action.
    with tempfile.TemporaryDirectory(prefix="detour-compile-") as directory:
        root = Path(directory)
        work = root / "data"
        work.mkdir()
        run_compiler("dlb", ["xf", str(HD / "nhdat")], work)
        (work / "dungeon").write_bytes(dungeon(depths))
        (root / "lab.des").write_text(source, encoding="ascii")
        run_compiler("lev_comp", ["lab.des"], root)
        for j in range(1, depths+1):
            name = f"detour{j}.lev"
            (root / name).rename(work / name)
        run_compiler("dlb", ["cf", str(root / "nhdat"), *sorted(p.name for p in work.iterdir())], work)
        return (root / "nhdat").read_bytes()


class Game:
    def __init__(self, grid, seed, lower_grid=None):
        check(nle.__version__ == "1.3.0", "Expected NLE 1.3.0")
        check(type(seed) is int and 0 < seed < 2**31 - 1000000, "Seed must be a positive integer")
        self.seed = seed
        self.levels = [list(grid)] if lower_grid is None else [list(grid), list(lower_grid)]
        self.symbols = [cells(grid, "@G" if lower_grid is None else "@>")]
        if lower_grid is not None:
            self.symbols.append(cells(lower_grid, "<G"))
        self.target_depth = len(self.levels)
        self.target = self.symbols[-1]["G"]
        self.source = "".join(describe(g, d+1, self.symbols[d]) for d, g in enumerate(self.levels))
        self.env = None

    def __enter__(self):
        check(self.env is None, "Game is already open")
        archive = compile_archive(self.source, self.target_depth)
        self.archive_sha256 = sha(archive)
        self.scratch = tempfile.TemporaryDirectory(prefix="detour-game-")
        try:
            (Path(self.scratch.name) / "nhdat").write_bytes(archive)
            self.env = nethack.Nethack(
                playername=PLAYER, hackdir=self.scratch.name, ttyrec=None,
                options=OPTIONS, spawn_monsters=False, fix_moon_phase=True,
                observation_keys=("chars", "blstats", "message", "misc"))
            self.reset()
        except BaseException:
            self.__exit__()
            raise
        return self

    def __exit__(self, *_):
        try:
            if self.env is not None:
                self.env.close()
        finally:
            self.env = None
            self.scratch.cleanup()

    def _observe(self, obs, terminal):
        chars, stats, msg, misc = obs
        frame = dict(blstats=stats.tolist(), misc=misc.tolist(), normal=bool(self.env.in_normal_game()),
                     terminal=bool(terminal),
                     message=msg.tobytes().split(b"\0", 1)[0].decode("latin1"),
                     screen_sha256=sha(chars.tobytes()))
        return frame

    def _finish(self, obs, terminal, key):
        # Only acknowledge explicit --More--. Never answer yes/no, menus or
        # direction prompts. Preserve the intermediate frame and actual key.
        frames = [self._observe(obs, terminal)]
        keys = key
        while not terminal and frames[-1]["misc"] == [0, 0, 1]:
            check(len(frames) < 8, "Too many --More-- prompts")
            obs, terminal = self.env.step(ord(" "))
            keys += " "
            frames.append(self._observe(obs, terminal))
        final = frames[-1]
        check(not terminal and final["normal"] and not any(final["misc"]),
              f"Unexpected terminal or menu: {final}")
        b = final["blstats"]
        depth = b[12]
        check(1 <= depth <= self.target_depth and b[23:25] == [0, depth],
              f"Unexpected native dungeon {b[23:25]}")
        ox, oy = ORIGIN
        pos = [b[0] - ox, b[1] - oy]
        screen = [r.tobytes().decode("latin1") for r in obs[0]]
        raw = [r[ox:ox+9] for r in screen[oy:oy+9]]
        grid = self._display(raw, depth, pos)
        messages = [f["message"] for f in frames if f["message"]]
        done = depth == self.target_depth and pos == self.target
        return dict(position=pos, depth=depth, grid=grid, native_grid=raw,
                    native_position=b[:2], done=done, keys=keys,
                    message="\n".join(messages), messages=messages, frames=frames,
                    moves=b[20], hp=b[10], hash=fingerprint(final))

    def _display(self, raw, depth, pos):
        x, y = pos
        check(0 <= x < 9 and 0 <= y < 9 and raw[y][x] == "@", "Avatar/stats mismatch")
        requested = self.levels[depth-1]
        render = []
        for j, row in enumerate(raw):
            line = ""
            for i, native in enumerate(row):
                cell = requested[j][i]
                # Native buried solid rock may be blank. A blank can never
                # match a requested floor, stair or player location.
                if (i, j) == (x, y):
                    check(cell != "#", "Entered a wall")
                    symbol = "@"
                elif cell == "#":
                    check(native in "-| ", f"Wall mismatch ({i},{j}): {native!r}")
                    symbol = "#"
                else:
                    expected = {"<": "<", ">": ">", "@": "<"}.get(cell, ".")
                    check(native == expected, f"Floor mismatch ({i},{j}): expected {expected!r}, saw {native!r}")
                    symbol = "." if cell == "@" else cell
                line += symbol
            render.append(line)
        return render

    def reset(self):
        check(self.env is not None, "Use with Game(...) as game")
        self.env.set_initial_seeds(self.seed, self.seed+1000000, False)
        obs = self.env.reset()
        check(tuple(self.env.get_current_seeds()[:3]) == (self.seed, self.seed+1000000, False),
              "Reset did not use requested seeds")
        self.initial = self.current = self._finish(obs, False, "")
        check(self.initial["depth"] == 1 and self.initial["position"] == self.symbols[0]["@"],
              "Spawn mismatch")
        check(self.initial["grid"] == self.levels[0], "Initial map mismatch")
        self.steps = []
        return self.current

    def step(self, action):
        check(self.env is not None and not self.current["done"], "Episode is closed or complete")
        check(action in KEYS, f"Unknown action {action}")
        old = self.current
        x, y = old["position"]
        depth = old["depth"]
        if action == "up":
            check(depth == 2, "Ascending from depth one is out of scope")
        key = KEYS[action]
        obs, terminal = self.env.step(ord(key))
        new = self._finish(obs, terminal, key)
        # Validate a real engine move after it happens. These checks never
        # substitute a different key, modify a coordinate or retry a move.
        expected_pos = [x, y]
        expected_depth = depth
        if action in DELTA:
            dx, dy = DELTA[action]
            nx, ny = x + dx, y + dy
            if 0 <= nx < 9 and 0 <= ny < 9 and self.levels[depth-1][ny][nx] != "#":
                expected_pos = [nx, ny]
        elif action == "down" and self.symbols[depth-1].get(">") == [x, y]:
            expected_pos = self.symbols[1]["<"]
            expected_depth = 2
        elif action == "up" and self.symbols[depth-1].get("<") == [x, y]:
            expected_pos = self.symbols[0][">"]
            expected_depth = 1
        check((new["depth"], new["position"]) == (expected_depth, expected_pos),
              f"Unexpected motion after {action}: {new}")
        new.update(action=action, key=key, from_position=[x, y], from_depth=depth,
                   moved=(depth != new["depth"] or [x, y] != new["position"]))
        self.current = new
        self.steps.append(new)
        return new

    def replay(self, actions):
        check(isinstance(actions, (list, tuple)) and all(a in KEYS for a in actions), "Invalid actions")
        self.reset()
        for action in actions:
            if self.current["done"]:
                break
            self.step(action)
        return self.result()

    def result(self):
        state = self.current
        return dict(seed=self.seed, display_seed=self.seed+1000000,
                    initial=self.initial, steps=list(self.steps), position=state["position"],
                    depth=state["depth"], target=self.target, target_depth=self.target_depth,
                    done=state["done"], success=state["done"], reason="goal" if state["done"] else "budget",
                    grid=state["grid"], hash=state["hash"], origin=list(ORIGIN),
                    source_sha256=sha(self.source.encode("ascii")), archive_sha256=self.archive_sha256)


def serve():
    # Adjacent requests for identical levels/seed can reuse the loaded native
    # library. replay() always sets both seeds and resets before any keys.
    previous = None
    with ExitStack() as stack:
        for line in sys.stdin:
            try:
                query = json.loads(line)
                signature = encode([query["grid"], query["seed"], query.get("lower_grid")])
                if previous != signature:
                    stack.close()
                    previous = None
                    game = stack.enter_context(Game(query["grid"], query["seed"], query.get("lower_grid")))
                    previous = signature
                result = game.replay(query["actions"])
                if "id" in query:
                    result["id"] = query["id"]
            except Exception as exc:
                stack.close()
                previous = None
                result = dict(error=type(exc).__name__, detail=str(exc))
            print(encode(result), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["serve"])
    parser.parse_args()
    serve()
