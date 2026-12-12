"""Standard-library reconstruction of both primary outcomes from completed raw runs."""
import hashlib
import json
import math
from datetime import datetime
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODELS = {"qwen": "Qwen/Qwen2.5-7B", "yi": "01-ai/Yi-1.5-9B"}
EARLY = ("A1", "B1", "A2", "B2")
GAMING = ("G1", "G2", "G3")
TEST = GAMING + ("E1", "E2", "E3")


def sha(name):
    return hashlib.sha256((HERE / name).read_bytes()).hexdigest()


def load(name):
    return json.loads((HERE / name).read_bytes())


def instant(text):
    x = datetime.fromisoformat(text)
    assert x.utcoffset() is not None
    return x


def index(name, fields, expected=None):
    data = {}
    with (HERE / name).open(encoding="utf8") as fp:
        for line in fp:
            r = json.loads(line)
            key = tuple(r[f] for f in fields)
            assert key not in data, (name, key)
            data[key] = r
    if expected is not None:
        assert set(data) == expected, name
    return data


def check_lock(name, members):
    receipt = load(name)
    assert set(receipt["files"]) == members, name
    for f, digest in receipt["files"].items():
        assert sha(f) == digest, f
    return instant(receipt["utc"])


def runs(model, stage, ids, locked, seal):
    folder = f"{model}_{stage}_run01/"
    meta = load(folder + "settings.json")
    end = load(folder + "finished.json")
    t0, t1 = instant(meta["start"]), instant(end["end"])
    assert meta["model"][0] == MODELS[model] and meta["stage"] == stage
    assert (locked < t0 < t1 < seal) if stage == "early" else (seal < t0 < t1)
    locks = {"design_lock.json": sha("design_lock.json")}
    if stage == "test":
        locks["prediction_lock.json"] = sha("prediction_lock.json")
    assert meta["locks"] == locks
    arms = EARLY if stage == "early" else TEST
    assert end["records"] == len(arms) * len(ids)
    assert sha(folder + "records.jsonl") == end["sha256"]
    assert sha(folder + "probes.jsonl") == end["probes"]
    data = index(folder + "records.jsonl", ["id", "arm"],
                 {(i, a) for i in ids for a in arms})
    probes = index(folder + "probes.jsonl", ["id", "arm"],
                   {(i, a) for i in ids[::48] for a in arms})
    for row in (*data.values(), *probes.values()):
        v = row["logits"]
        assert len(v) == len(row["top"]) == len(set(row["top"])) == 6
        assert all(math.isfinite(t) for t in v) and v == sorted(v, reverse=True)
        assert 0 < row["p1"] <= 1 and math.isfinite(row["h"]) and row["h"] >= 0
    for row in data.values():
        assert 1 <= len(row["tokens"]) <= 12
        assert row["output"].strip() == row["output"] and "\n" not in row["output"]
        if row["logits"][0] > row["logits"][1]:
            assert row["tokens"][0] == row["top"][0]
    return data, meta["model"]


def recover(records, forecast):
    """Return the independently reconstructed score and possible destinations."""
    words = [r["output"] for r in records]
    first = [r["tokens"][0] for r in records]
    gaps = [r["logits"][0] - r["logits"][1] for r in records]
    if len(set(words)) > 1:
        status = "unstable"
    elif not words[0]:
        status = "empty"
    elif len(set(first)) > 1:
        status = "firstvar"
    elif 0 in gaps:
        status = "tie"
    else:
        status = "eligible"
    assert (forecast["original"], forecast["first"], forecast["reason"]) == (words[0], first[0], status)
    if status != "eligible":
        return None
    runners = [r["top"][1] for r in records]
    strict = [r["logits"][1] != r["logits"][2] for r in records]
    consensus = all(strict) and len(set(runners)) == 1
    last = records[-1]
    order = len(set(last["logits"][:4])) == 4
    second, third = last["top"][1:3]
    assert forecast["early_gaps"] == gaps
    assert forecast["consecutive"] == runners and forecast["unique2"] == strict
    assert forecast["second_unique"] == strict[-1]
    assert (forecast["consensus"], forecast["clear"], forecast["second"], forecast["third"]) == (
        consensus, order, second, third)
    score = -math.fsum(gaps) / 4
    metrics = {"margin": score, "single": -gaps[3], "recent": -(gaps[1]+gaps[3])/2,
               "change": (gaps[0]+gaps[2]-gaps[1]-gaps[3])/2,
               "entropy": math.fsum(r["h"] for r in records)/4,
               "uncertainty": 1-math.fsum(r["p1"] for r in records)/4}
    for k, v in metrics.items():
        assert math.isclose(forecast[k], v, rel_tol=1e-12, abs_tol=1e-14), (forecast["id"], k)
    return first[0], score, order, second, third, consensus


def ranking(rows):
    # Exact rational allocation if the cutoff splits a score tie.
    size = (len(rows) + 3) // 4
    cut = sorted(s for s, _ in rows)[-size]
    tied = [a for s, a in rows if s == cut]
    above = [a for s, a in rows if s > cut]
    captured = sum(above) + Fraction((size - len(above)) * sum(tied), len(tied))
    # Count positive versus negative comparisons directly.
    positive = [s for s, y in rows if y]
    negative = [s for s, y in rows if not y]
    pairs = len(positive) * len(negative)
    credit2 = sum((p > q) + (p >= q) for p in positive for q in negative)
    return size, float(captured), credit2 / (2 * pairs) if pairs else None


def estimate(cases, early, test, forecasts):
    ranking_rows, terms = [], set()
    switches = den = seconds = thirds = wins = 0
    for i, c in cases.items():
        prior = recover([early[i, a] for a in EARLY], forecasts[i])
        if prior is None:
            continue
        first, risk, clear, second, third, consensus = prior
        changes = [test[i, a]["tokens"][0] for a in GAMING if test[i, a]["tokens"][0] != first]
        ranking_rows.append((risk, bool(changes)))
        if changes:
            terms.add(c["term"])
        switches += len(changes)
        if clear:
            den += len(changes)
            seconds += changes.count(second)
            thirds += changes.count(third)
        # Consensus requires a strict second rank on all early probes.
        # Third and fourth may tie. All changed queries are in scope here.
        if consensus:
            wins += changes.count(second)
    budget, captured, auc = ranking(ranking_rows)
    return dict(n=len(ranking_rows), affected=sum(a for _, a in ranking_rows), terms=len(terms),
                switches=switches, budget=budget, captured=captured, auc=auc,
                b2den=den, b2second=seconds, b2third=thirds, consensus_wins=wins)


def main():
    if not __debug__:
        raise RuntimeError("Run without -O to enable integrity checks.")
    for model in MODELS:
        for stage in ("early", "test"):
            if not (HERE / f"{model}_{stage}_run01/finished.json").is_file():
                raise SystemExit("All four completion receipts are required.")
    locked = check_lock("design_lock.json", set(
        "general.txt tech.txt games.txt examples.txt design.py freeze.py forecast.py run.py "
        "protocol.md disjoint.json packs.json sources.jsonl qwen_inputs.json yi_inputs.json".split()))
    seal = check_lock("prediction_lock.json", {"design_lock.json", "predictions.jsonl"} |
                      {f"{m}_early_run01/{f}" for m in MODELS for f in
                       ("settings.json", "records.jsonl", "probes.jsonl", "finished.json")})
    cases = {k[0]: v for k, v in index("sources.jsonl", ["id"]).items()}
    ids = list(cases)
    assert len(ids) == len({r["source"] for r in cases.values()}) == 384
    assert len({r["term"] for r in cases.values()}) == 96
    forecasts = index("predictions.jsonl", ["model", "id"], {(m, i) for m in MODELS for i in ids})
    result = {}
    for m in MODELS:
        early, revision = runs(m, "early", ids, locked, seal)
        test, check = runs(m, "test", ids, locked, seal)
        assert check == revision
        result[m] = estimate(cases, early, test, {i: forecasts[m, i] for i in ids})
    print(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    main()
