"""Recount paired structural-review flags from the frozen translation replay."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import sys


REPORT = Path(__file__).resolve().parent
PROJECT = REPORT.parents[1]
REPLAY = PROJECT / "reports/replay-pilot-20260927"
ARMS = ("random_matched", "targeted")
LOOP_EXAMPLE = "EK2-ce8d2e9e7d999e4b7d7c"

sys.dont_write_bytecode = True
sys.path.insert(0, str(PROJECT / "scripts"))
from diagnose_replay_data_20260927 import features, findings


def fingerprint(path):
    data = path.read_bytes()
    return {
        "path": path.relative_to(PROJECT).as_posix(),
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    }


def read(path):
    return json.loads(path.read_bytes())


def pair_counts(states):
    counts = Counter(states)
    both = counts[True, True]
    random_only = counts[True, False]
    targeted_only = counts[False, True]
    return {
        "pairs": sum(counts.values()),
        "random_matched_flagged": random_only + both,
        "targeted_flagged": targeted_only + both,
        "both_flagged": both,
        "only_random_matched": random_only,
        "only_targeted": targeted_only,
        "neither_flagged": counts[False, False],
    }


def analyze(rows, raw):
    ids = {row["segment_id"] for row in rows}
    assert len(ids) == len(rows) and all(set(raw[arm]) == ids for arm in ARMS)
    all_states = []
    by_complexity = {"complex": [], "other": []}
    cases = []
    stops = {arm: Counter() for arm in ARMS}
    for row in rows:
        segment = row["segment_id"]
        complexity = "complex" if features(row["source"])["complex"] else "other"
        result = {}
        for arm in ARMS:
            generation = raw[arm][segment]
            assert generation["arm"] == arm
            assert generation["group_id"] == row["group_id"]
            assert generation["raw_text"].strip() == row["translations"][arm]
            assert len(generation["generated_token_ids"]) == generation["output_tokens"]
            check = findings(row["source"], row["translations"][arm])
            assert check == row["checks"][arm]
            stops[arm][generation["stop_reason"]] += 1
            result[arm] = {
                "flags": check["syntax_review_flags"],
                "repeated_dynamic_variables": check["large_dynamic_repetition"],
                "output_tokens": generation["output_tokens"],
                "stop_reason": generation["stop_reason"],
            }
        state = tuple(bool(result[arm]["flags"]) for arm in ARMS)
        all_states.append(state)
        by_complexity[complexity].append(state)
        if any(state) or segment == LOOP_EXAMPLE:
            case = {
                "segment_id": segment,
                "module": row["module"],
                "source_complexity": complexity,
                "replay": result,
            }
            if segment == LOOP_EXAMPLE:
                case["parent_large_dynamic_repetition"] = row["checks"]["G_parent"]["large_dynamic_repetition"]
            cases.append(case)
    return {
        "total": pair_counts(all_states),
        "by_source_complexity": {name: pair_counts(states) for name, states in by_complexity.items()},
        "stop_reasons": {arm: dict(stops[arm]) for arm in ARMS},
        "cases": cases,
    }


def main():
    protocol = PROJECT / "configs/replay_pilot_20260927.json"
    summary = REPLAY / "summary.json"
    audit = REPLAY / "independent-audit.json"
    scorer_link = REPLAY / "output-link-audit.json"
    config = read(protocol)
    archived = read(summary)["splits"]
    archived_audit = read(audit)
    assert archived_audit["status"] == "PASS" and archived_audit["exact_pairwise_module_target_token_matching"]
    assert archived_audit["same_parent"] and archived_audit["fixed_final_step"] == config["steps"]
    frozen = {
        record["path"].split("/qwen-lora-translation/", 1)[1]: record
        for record in read(scorer_link)["sources"]
    }
    inputs = [
        fingerprint(path)
        for path in (protocol, summary, audit, scorer_link, PROJECT / "scripts/diagnose_replay_data_20260927.py",
                     PROJECT / "scripts/corpus_rules.py")
    ]
    splits = {}
    split_ids = {}
    for split, expected in (("dev200", 200), ("regression300", 300)):
        comparison = REPLAY / f"{split}.comparison.json"
        rows = read(comparison)
        assert len(rows) == expected
        split_ids[split] = {r["segment_id"] for r in rows}
        raw = {}
        paths = [comparison]
        for arm in ARMS:
            path = PROJECT / config["arms"][arm]["run"] / "outputs" / f"{split}.jsonl"
            records = [json.loads(line) for line in path.read_bytes().splitlines()]
            assert len(records) == len({r["segment_id"] for r in records}) == expected
            raw[arm] = {r["segment_id"]: r for r in records}
            paths.append(path)
        for path in paths:
            record = fingerprint(path)
            assert record["sha256"] == frozen[record["path"]]["sha256"]
            assert record["bytes"] == frozen[record["path"]]["bytes"]
            inputs.append(record)
        result = analyze(rows, raw)
        for arm in ARMS:
            assert result["total"][f"{arm}_flagged"] == archived[split]["diagnostics"][arm]["syntax_review_candidates"]
        splits[split] = result
    assert split_ids["dev200"].isdisjoint(split_ids["regression300"])

    training = {
        arm: {key: config["arms"][arm][key] for key in ("rows", "complex_rows", "supervised_tokens")}
        for arm in ARMS
    }
    print(json.dumps({
        "scope": "Retrospective analysis of archived outputs",
        "methods": {
            "unit": "Same English segment translated by both replay arms",
            "complexity": "At least four bracket expressions or one bracket expression containing a function call as defined by the original replay",
            "flag": "One or more syntax_review_flags in the original structural screen",
            "human_semantic_review": "NOT_RUN",
            "model_execution": "NOT_RUN",
        },
        "training": {"updates_per_arm": config["steps"], "arms": training},
        "splits": splits,
        "pooled_descriptive": {
            key: sum(split["total"][key] for split in splits.values())
            for key in splits["dev200"]["total"]
        },
        "inputs": inputs,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
