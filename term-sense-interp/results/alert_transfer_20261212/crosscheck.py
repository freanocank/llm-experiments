"""Reconstruct study eligibility, forecast probabilities and primary results with the standard library."""
import hashlib
import json
import math
from pathlib import Path

if not __debug__:
    raise RuntimeError("Run without -O so all verification checks are active.")

BASE = Path(__file__).resolve().parent
MODELS = ("qwen", "yi")
EARLY = ("A1", "A2", "B1", "B2")
TEST = ("G1", "G2", "E1", "E2")
SPECS = {"old": ["A"], "latest": ["B"], "trajectory": ["A", "D"]}


def load(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def indexed(path, key, expected):
    result = {}
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            k = key(row)
            assert k not in result, (path, k)
            result[k] = row
    assert set(result) == expected, path
    return result


def check_lock(name):
    lock = load(BASE / name)
    for entry in lock["files"]:
        path = BASE.parents[2] / entry["path"]
        # Inputs outside this batch are historical. The forecasts use the frozen coefficients.
        if BASE in path.parents:
            assert path.stat().st_size == entry["bytes"] and sha(path) == entry["sha256"], path
    return lock


def cases():
    table = {}
    for family in ("rpg", "play", "ui"):
        for idx, line in enumerate((BASE / (family + ".txt")).read_text(encoding="utf-8").splitlines(), 1):
            term, g, o, *examples = line.split("|")
            lists = {"G": set(g.casefold().split(",")), "O": set(o.casefold().split(","))}
            assert len(examples) == 4 and lists["G"].isdisjoint(lists["O"])
            for suffix, source in zip(("1G", "1O", "2G", "2O"), examples):
                key = f"{family}{idx:02}-{suffix}"
                table[key] = dict(lists, sense=suffix[1], family=family, term=term,
                                  source=source.replace("[", "").replace("]", ""))
    assert len(table) == 240 and len({c["term"] for c in table.values()}) == 60
    saved = indexed(BASE / "sentences.jsonl", lambda r: r["id"], set(table))
    for i, c in table.items():
        for k in c:
            v = saved[i][k]
            assert c[k] == ({t.casefold() for t in v} if k in ("G", "O") else v), (i, k)
    return table


def inputs(model, table):
    data = indexed(BASE / (model + "_inputs.jsonl"), lambda r: (r["id"], r["kind"] + str(r["pack"])),
                   {(i, arm) for i in table for arm in EARLY + TEST})
    pairs = {}
    for (i, arm), row in data.items():
        prefixes = tuple(tokens[0] for tokens in row["candidates"])
        assert len(prefixes) == 2 and row["distinct"] == (prefixes[0] != prefixes[1])
        assert pairs.setdefault(i, prefixes) == prefixes
    return pairs


def records(model, stage, table):
    folder = BASE / f"{model}_{stage}_run01"
    receipt = load(folder / "finished.json")
    path = folder / "records.jsonl"
    assert receipt["records"] == 960 and sha(path) == receipt["sha256"]
    config = load(folder / "settings.json")
    assert config["stage"] == stage and config["design_sha256"] == sha(BASE / "design_lock.json")
    if stage == "test":
        assert config["prediction_sha256"] == sha(BASE / "prediction_lock.json")
    arms = EARLY if stage == "early" else TEST
    data = indexed(path, lambda r: (r["id"], r["arm"]), {(i, arm) for i in table for arm in arms})
    for row in data.values():
        assert row["output"] == row["output"].strip() and "\n" not in row["output"]
        assert row["margin"] == row["logits"][0] - row["logits"][1]
    return data


def label(case, text):
    value = text.strip().casefold()
    if value in case["G"]:
        return "G"
    return "O" if value in case["O"] else "?"


def scores(model, table, predictions):
    coefficients = load(BASE / "coefficients.json")
    prefixes = inputs(model, table)
    early = records(model, "early", table)
    probabilities = {}
    for i, c in table.items():
        forecast = predictions[model, i]
        assert all(forecast[k] == c[k] for k in ("family", "term", "sense"))
        history = [early[i, a]["output"] for a in EARLY]
        stable = len(set(history)) == 1
        assert history == forecast["history"] and forecast["old"] == (history[0] if stable else None)
        if len(set(prefixes[i])) < 2:
            reason = "shared_prefix"
        elif not stable:
            reason = "unstable"
        elif label(c, history[0]) != c["sense"]:
            reason = "not_intended"
        else:
            reason = "eligible"
        assert reason == forecast["reason"], (model, i, reason)
        if reason != "eligible":
            assert "prob" not in forecast
            continue
        correct = int(c["sense"] == "O")
        aligned = all(early[i, a]["token_ids"][0] == prefixes[i][correct] for a in EARLY)
        assert aligned == forecast["aligned"]
        x = {}
        for kind in ("A", "B"):
            raw = [early[i, kind + n]["logits"] for n in ("1", "2")]
            x[kind] = math.fsum(v[1 - correct] - v[correct] for v in raw) / 2
        x["D"] = x["B"] - x["A"]
        assert all(x[k] == forecast[k] for k in x), (model, i)
        probs = forecast["prob"]
        assert set(probs) == set(SPECS)
        for view, columns in SPECS.items():
            spec = coefficients[view]
            assert spec["features"] == columns and spec["columns"] == ["intercept", "yi"] + columns
            intercept, yi, *weights = spec["beta"]
            assert len(weights) == len(columns) == len(spec["mu"]) == len(spec["sd"])
            terms = [w * ((x[k] - mu) / sd)
                     for w, k, mu, sd in zip(weights, columns, spec["mu"], spec["sd"])]
            logit = intercept + yi * (model == "yi") + math.fsum(terms)
            p = 1 / (1 + math.exp(-logit))
            assert 0 < probs[view] < 1 and math.isclose(probs[view], p, rel_tol=1e-13, abs_tol=1e-15)
        # Preserve exact ties as stored in the pre-test predictions.
        probabilities[i] = probs
    return probabilities


def captured(rows):
    """Expected number of affected items reviewed, sharing a boundary tie equally."""
    if not rows:
        return 0.0
    budget = math.ceil(len(rows) / 4)
    limit = sorted((p for p, _ in rows), reverse=True)[budget - 1]
    above = [hit for p, hit in rows if p > limit]
    tied = [hit for p, hit in rows if p == limit]
    return sum(above) + sum(tied) * (budget - len(above)) / len(tied)


def results(model, table, predictions):
    risk = scores(model, table, predictions)
    test = records(model, "test", table)
    classified = {(i, arm): label(table[i], r["output"]) for (i, arm), r in test.items()}
    hits = {}
    for i in risk:
        opposite = "G" if table[i]["sense"] == "O" else "O"
        hits[i] = sum(classified[i, a] == opposite for a in ("G1", "G2"))
    loss, found = {}, {}
    for view in SPECS:
        # Average two binary log losses per item, including unknowns as non-events.
        losses = []
        by_sense = {"G": [], "O": []}
        for i, p_by_view in risk.items():
            p = p_by_view[view]
            count = hits[i]
            losses.append(-count * math.log(p) - (2 - count) * math.log1p(-p))
            by_sense[table[i]["sense"]].append((p, count > 0))
        loss[view] = math.fsum(losses) / (2 * len(risk))
        found[view] = sum(captured(group) for group in by_sense.values())
    return dict(eligible=len(risk), events=sum(hits.values()), loss=loss, captured=found)


def main():
    for model in MODELS:
        if not (BASE / f"{model}_test_run01" / "finished.json").is_file():
            raise SystemExit("Both test runs must finish before cross-checking.")
    check_lock("design_lock.json")
    lock = check_lock("prediction_lock.json")
    assert lock["design_sha256"] == sha(BASE / "design_lock.json")
    table = cases()
    predictions = indexed(BASE / "predictions.jsonl", lambda r: (r["model"], r["id"]),
                          {(m, i) for m in MODELS for i in table})
    print(json.dumps({m: results(m, table, predictions) for m in MODELS}, allow_nan=False))


if __name__ == "__main__":
    main()
