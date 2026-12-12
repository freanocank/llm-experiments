"""Supplementary sensitivity analysis, outside the primary study.

Re-evaluate the first-position logits on entire prompts without cache reuse.
Retain the original grouping, item order, model snapshots, MPS dtype and
attention backend. Keep the original eligibility, forecasts, reference token
and B2 destinations. Change only the observed test argmax. In a second
analysis restrict to eligible items with matching, untied full-prompt early
argmaxes in all four conditions. These are paired numerical checks on the
same inputs, not additional outcomes or a new human assessment.

Usage with the original local checkpoint environment, in separate processes:
  python -B fullcheck.py run qwen
  python -B fullcheck.py run yi
  python -B fullcheck.py summarize
Model-free verification from the saved logits and recorded argmaxes:
  python3 -B fullcheck.py check
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
from itertools import groupby
import json
import math
from pathlib import Path
import platform
import sys
import time

if not __debug__:
    raise SystemExit("Re-run without -O for integrity checks.")

B = Path(__file__).resolve().parent
DEST = B / "full_forward"
MODELS = ("qwen", "yi")
ARMS = {"early": ("A1", "B1", "A2", "B2"), "test": ("G1", "E1", "G2", "E2", "G3", "E3")}
G = ("G1", "G2", "G3")
E = ("E1", "E2", "E3")


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(p):
    return json.loads(p.read_bytes())


def read(p):
    with p.open(encoding="utf8") as f:
        yield from map(json.loads, f)


def write(p, x):
    with p.open("x", encoding="utf8") as f:
        json.dump(x, f, indent=2, allow_nan=False)
        f.write("\n")


def now():
    return datetime.now(timezone.utc).isoformat()


def folder(model, stage):
    return B / f"{model}_{stage}_run01"


def verified_sources(model):
    for m in MODELS:
        for stage in ARMS:
            if not (folder(m, stage) / "finished.json").is_file():
                raise SystemExit("All four original runs must first be complete.")
    files = [B / "design_lock.json", B / "prediction_lock.json", B / "fullcheck.py"]
    design, seal = map(load, files[:2])
    for lock in (design, seal):
        for name, expected in lock["files"].items():
            assert sha(B / name) == expected, name
    files.extend([B / (model + "_inputs.json"), B / "sources.jsonl", B / "predictions.jsonl"])
    for stage in ARMS:
        p = folder(model, stage)
        files.extend(p / k for k in ("settings.json", "finished.json", "records.jsonl"))
        cfg, done = load(p / "settings.json"), load(p / "finished.json")
        assert cfg["locks"]["design_lock.json"] == sha(files[0])
        if stage == "early":
            assert design["utc"] < cfg["start"] < done["end"] < seal["utc"]
        else:
            assert seal["utc"] < cfg["start"] < done["end"]
            assert cfg["locks"]["prediction_lock.json"] == sha(files[1])
        assert done["records"] == 384 * len(ARMS[stage])
        assert done["sha256"] == sha(p / "records.jsonl")
    return {str(p.relative_to(B)): sha(p) for p in files}


def batches(model):
    packs = load(B / (model + "_inputs.json"))
    for stage, names in ARMS.items():
        rec = read(folder(model, stage) / "records.jsonl")
        for num, (idx, group) in enumerate(groupby(rec, key=lambda r:r["batch"])):
            batch = list(group)
            arm = batch[0]["arm"]
            assert arm in names and idx == num and 1 <= len(batch) <= 48
            assert all(r["arm"] == arm and r["n"] == len(batch) for r in batch)
            pack = packs[arm]
            ids = [pack["prefix"] + pack["items"][r["id"]]["suffix"] for r in batch]
            assert len(set(map(len, ids))) == 1
            yield stage, batch, ids


def infer(model):
    sources = verified_sources(model)
    from design import snapshot, MODELS as revisions
    import torch
    import transformers
    from transformers import AutoModelForCausalLM
    cfg = load(folder(model, "early") / "settings.json")
    test = load(folder(model, "test") / "settings.json")
    for key in ("model", "device", "dtype", "attention", "seed", "torch", "transformers"):
        assert cfg[key] == test[key]
    assert cfg["model"] == list(revisions[model])
    assert (torch.__version__, transformers.__version__) == (cfg["torch"], cfg["transformers"])
    assert (cfg["device"], cfg["dtype"], cfg["attention"]) == ("mps", "bfloat16", "sdpa")
    assert torch.backends.mps.is_available()
    torch.manual_seed(cfg["seed"])
    torch.set_num_threads(4)
    DEST.mkdir(exist_ok=True)
    prefix = DEST / (model + "_settings.json")
    settings = {k: cfg[k] for k in ("model", "device", "dtype", "attention", "seed", "torch", "transformers")}
    settings.update(start=now(), python=platform.python_version(), platform=platform.platform(), sources=sources,
                    use_cache=False, logits_to_keep=1, full_prompts=True, subsequent_tokens=False,
                    batches="same members and order as original, prefix concatenated with suffix, no padding",
                    command=f"../../.venv/bin/python -B fullcheck.py run {model}")
    write(prefix, settings)
    print(settings["start"], model, "starting", flush=True)
    start = time.monotonic()
    net = AutoModelForCausalLM.from_pretrained(snapshot(model), local_files_only=True, dtype=torch.bfloat16,
                                                attn_implementation="sdpa").to("mps").eval()
    output = DEST / (model + "_records.jsonl")
    count = 0
    nchunks = 0
    with torch.inference_mode(), output.open("x") as f:
        for stage, rows, ids in batches(model):
            x = torch.tensor(ids, device="mps")
            z = net(input_ids=x, use_cache=False, logits_to_keep=1).logits[:, -1, :]
            winners = z.argmax(dim=1).tolist()
            zcpu = z.float().cpu()
            assert torch.isfinite(zcpu).all()
            values, top = zcpu.topk(6, dim=1)
            for r, a, v, t in zip(rows, winners, values.tolist(), top.tolist()):
                entry = dict(id=r["id"], arm=r["arm"], batch=r["batch"], n=len(rows),
                             length=len(ids[0]), argmax=a, top=t, logits=v)
                print(json.dumps(entry, separators=(",", ":"), allow_nan=False), file=f)
            count += len(rows)
            nchunks += 1
            f.flush()
            if count % 384 == 0 or nchunks == 5:
                print(now(), model, stage, rows[0]["arm"], count, round(time.monotonic()-start, 1), flush=True)
            del z, x
    assert count == 3840 and sources == verified_sources(model)
    write(DEST / (model + "_finished.json"),
          dict(end=now(), records=count, batches=nchunks, seconds=time.monotonic()-start,
               sha256=sha(output), settings_sha256=sha(prefix)))


def divide(a, b):
    return a / b if b else None


def rank(rows):
    # The budget is defined per eligible sentence, with fractional cutoff ties.
    k = (len(rows)+3)//4
    cut = sorted(s for s, _ in rows)[-k]
    share = (k-sum(s>cut for s,_ in rows)) / sum(s==cut for s,_ in rows)
    caught = sum((1 if s>cut else share if s==cut else 0) for s,y in rows if y)
    pos = [s for s,y in rows if y]
    neg = [s for s,y in rows if not y]
    auc = divide(sum((s>n) + .5*(s==n) for s in pos for n in neg), len(pos)*len(neg))
    return dict(captured=caught, precision=divide(caught,k), recall=divide(caught,len(pos)), auc=auc)


def outcomes(ids, pred, terms, new, arms):
    affected = set()
    changes = []
    for i in ids:
        for a in arms:
            if new[i,a] != pred[i]["first"]:
                affected.add(i)
                changes.append((i,new[i,a]))
    distinct = [(i,t) for i,t in changes if pred[i]["clear"]]
    second = sum(pred[i]["second"]==t for i,t in distinct)
    third = sum(pred[i]["third"]==t for i,t in distinct)
    wins = sum(pred[i]["consensus"] and pred[i]["second"]==t for i,t in changes)
    output = dict(n=len(ids), affected=len(affected), terms=len({terms[i] for i in affected}),
                  queries=len(ids)*len(arms), switches=len(changes), budget=(len(ids)+3)//4,
                  b2den=len(distinct), b2terms=len({terms[i] for i,t in distinct}),
                  b2second=second, b2third=third, b2_difference=divide(second-third,len(distinct)),
                  consensus_wins=wins, consensus_fraction=divide(wins,len(changes)),
                  chance_recall=divide((len(ids)+3)//4,len(ids)))
    for key in ("margin","single","recent","entropy","uncertainty","change"):
        output[key] = rank([(pred[i][key], i in affected) for i in ids])
    return output


def verify(model):
    prefix = DEST / (model + "_settings.json")
    output = DEST / (model + "_records.jsonl")
    settings = load(prefix)
    done = load(DEST / (model + "_finished.json"))
    assert done["settings_sha256"] == sha(prefix) and done["sha256"] == sha(output)
    assert settings["sources"] == verified_sources(model)
    assert not settings["use_cache"] and settings["full_prompts"] and not settings["subsequent_tokens"]
    assert settings["start"] < done["end"]
    for stage in ARMS:
        cfg = load(folder(model, stage) / "settings.json")
        assert all(settings[k]==cfg[k] for k in ("model","device","dtype","attention","seed","torch","transformers"))
    records = iter(read(output))
    data, arg, original = {}, {}, {}
    num = 0
    for stage, rows, ids in batches(model):
        num += 1
        for old in rows:
            full = next(records)
            for k in ("id","arm","batch","n"):
                assert full[k]==old[k]
            assert full["length"] == len(ids[0])
            v = full["logits"]
            assert len(set(full["top"])) == len(full["top"]) == len(v) == 6
            assert all(math.isfinite(x) for x in v) and v==sorted(v,reverse=True)
            if v[0] > v[1]:
                assert full["top"][0] == full["argmax"]
            key = old["id"], old["arm"]
            assert key not in data
            arg[key] = full["argmax"]
            original[key] = old["tokens"][0]
            data[key] = (original[key] == arg[key], old["logits"][0]==old["logits"][1], v[0]==v[1])
    assert next(records,None) is None and len(data)==done["records"]==3840 and num==done["batches"]
    terms = {r["id"]:r["term"] for r in read(B/"sources.jsonl")}
    pred = {r["id"]:r for r in read(B/"predictions.jsonl") if r["model"]==model and r["reason"]=="eligible"}
    assert all((i,a) in data for i in terms for a in ARMS["early"]+ARMS["test"])
    assert all(pred[i]["first"]==original[i,a] and not data[i,a][1] for i in pred for a in ARMS["early"])
    def agreement(keys):
        a = [data[k] for k in keys]
        matches = sum(v[0] for v in a)
        untied = [v for v in a if not v[1] and not v[2]]
        return dict(n=len(a), exact=matches, rate=divide(matches,len(a)), old_ties=sum(v[1] for v in a),
                    full_ties=sum(v[2] for v in a), ties_either=len(a)-len(untied), neither_tied=len(untied),
                    untied_disagreements=sum(not v[0] for v in untied))
    both = [i for i in pred if all(data[i,a][0] and not data[i,a][2] for a in ARMS["early"])]
    return dict(agreement={"all":agreement(data), "early":agreement((i,a) for i in terms for a in ARMS["early"]),
                "test":agreement((i,a) for i in terms for a in ARMS["test"]),
                "eligible_gaming":agreement((i,a) for i in pred for a in G)},
                fixed={name:outcomes(list(pred),pred,terms,ids,arms)
                       for name,ids,arms in (("original",original,G),("gaming",arg,G),("everyday",arg,E))},
                matched_early={name:outcomes(both,pred,terms,ids,arms)
                               for name,ids,arms in (("original",original,G),("gaming",arg,G),("everyday",arg,E))})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="mode",required=True)
    subs.add_parser("run").add_argument("model",choices=MODELS)
    subs.add_parser("summarize")
    subs.add_parser("check")
    args = parser.parse_args()
    if args.mode == "run":
        infer(args.model)
    else:
        summary = {m:verify(m) for m in MODELS}
        path = DEST / "summary.json"
        if args.mode == "summarize":
            write(path,summary)
        else:
            assert load(path)==summary
        print(json.dumps(summary,allow_nan=False))


if __name__ == "__main__":
    main()
