"""Complete protocol subgroup uncertainty after the main results, using saved records only.

Run ../../.venv/bin/python -B supplement.py. The first run creates supplement.json.
Later runs recompute and compare bytes without overwriting any results.
"""
import json
import sys

sys.dont_write_bytecode = True
from analyze import SEED, ledger, summarize
from prepare import BASE, MODELS, digest, obj, verify


def subgroup(model, name, rows, packs, original):
    estimate = summarize(rows, packs, endpoint="opposite", interval=True)
    # JSON stores pack tuples as lists. The original subgroup intervals were null.
    estimate["packs"] = list(packs)
    for key, value in original.items():
        if key != "interval" and estimate[key] != value:
            raise ValueError(f"Disagreement with estimates.json for {model}/{name}/{key}")

    if len(estimate["affected_nouns"]) < 2 or not estimate["pairs"]:
        estimate.update(
            status="insufficient_affected_nouns" if len(estimate["affected_nouns"]) < 2
            else "no_comparable_pairs",
            draws=0, undefined_draws=None, drop_range=None, drop_one_noun=None,
        )
    else:
        estimate.update(status="computed", draws=10000)
    return estimate


def compute():
    verify()
    original = obj(BASE / "estimates.json")
    sources = ["lock.json", "analyze.py", "estimates.json", "supplement.py"]
    sources += [f"{m}_run01/records.jsonl" for m in MODELS]
    report = {"metadata": {
        "scope": "Post-results supplement completing the planned per-pack and per-sense "
                 "comparisons in protocol.md. No model inference or changes to primary results.",
        "contrast": "Concordance(-P) minus concordance(-M) for opposite-list hits.",
        "method": "Paired 95% percentile interval from defined whole-noun bootstrap draws. "
                  "Drop range omits one eligible noun at a time within each subgroup.",
        "insufficient": "Fewer than two affected nouns or no comparable pairs means descriptive "
                        "results only. Zero draws and null uncertainty fields indicate no resampling.",
        "seed": SEED,
        "sha256": {name: digest(BASE / name) for name in sources},
    }}
    for model in MODELS:
        _, rows = ledger(model)
        groups = {pack: (rows, (pack,)) for pack in ("G1", "G2", "E1", "E2")}
        for sense in ("G", "O"):
            groups["sense_" + sense] = ([r for r in rows if r["sense"] == sense], ("G1", "G2"))
        report[model] = {
            name: subgroup(model, name, subset, packs, original[model][name])
            for name, (subset, packs) in groups.items()
        }
    return report


if __name__ == "__main__":
    path = BASE / "supplement.json"
    content = (json.dumps(compute(), ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()
    if path.exists():
        if path.read_bytes() != content:
            raise SystemExit("supplement.json differs. Existing output was left untouched.")
        print("Verified", path.name, digest(path))
    else:
        with path.open("xb") as output:
            output.write(content)
        print("Created", path.name, digest(path))
