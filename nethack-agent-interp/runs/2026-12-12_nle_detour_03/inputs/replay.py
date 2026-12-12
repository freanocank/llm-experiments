"""Re-execute the supplied detour orders, without any inference or action edits.

NLE venv: python -B inputs/replay.py generate | verify
A clean Python with only the standard library: python -B inputs/verify_replay.py
"""

import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path
import tempfile
from engine import Game, encode
from lock import check, sha
assert sha(Path(__file__).resolve().with_name("verify_replay.py")) == "d02e9b49d58acba68aacd6fbcad0868cd0601a34757274a58bd35d84fdfbc611"
from verify_replay import ORDERS, EPISODES, CHECKS, orders, summary, inspect, check_cases


def replays(rows, io, verify):
    previous = None
    with ExitStack() as stack:
        for n, row in enumerate(rows, 1):
            case = row["grid"], row["seed"]
            if previous != case:
                stack.close()
                game = stack.enter_context(Game(*case))
                previous = case
            actions = row["actions"]
            result = game.replay(actions)
            if not verify:
                repeat = game.replay(actions)
                assert result == repeat, (row["id"], row["arm"], "unreproducible replay")
            ep = dict(id=row["id"], arm=row["arm"], actions=actions, **result)
            inspect(row, ep)
            data = (encode(ep)+"\n").encode("ascii")
            if verify:
                assert io.readline() == data, (row["id"], row["arm"], "record mismatch")
            else:
                io.write(data)
            if n % 100 == 0 or n == len(rows):
                print(n, len(rows), flush=True)
        if verify:
            assert not io.read()


def run(verify):
    check('replay')
    source = sha(ORDERS)
    rows = orders()
    check_cases(rows)
    if verify:
        with EPISODES.open("rb") as io:
            replays(rows, io, True)
        result = summary(rows)
        assert result["orders_sha256"] == source and result == json.loads(CHECKS.read_bytes())
    else:
        assert not EPISODES.exists() and not CHECKS.exists()
        with tempfile.TemporaryDirectory(dir=EPISODES.parent, prefix="replay-") as scratch:
            records = Path(scratch)/EPISODES.name
            checks = Path(scratch)/CHECKS.name
            with records.open("xb") as io:
                replays(rows, io, False)
            result = summary(rows, records)
            assert result["orders_sha256"] == source
            checks.write_text(json.dumps(result, indent=2, sort_keys=True)+"\n")
            os.link(records, EPISODES)
            os.link(checks, CHECKS)
    print("PASS", "verify" if verify else "generate", encode(result), flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run Python with assertions enabled")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["generate", "verify"])
    run(p.parse_args().mode == "verify")
