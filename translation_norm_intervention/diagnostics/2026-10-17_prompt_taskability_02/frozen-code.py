"""Bounded clean-baseline prompt diagnostic using only six exploration cases."""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

import torch


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-run", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if (args.output / "results.jsonl").exists():
        raise FileExistsError("Use a new diagnostic ID")
    sys.path.insert(0, str(args.source_run.resolve() / "frozen/code"))
    from model_ops import Engine, save_logits
    protocol = json.loads((args.source_run / "frozen/protocol.json").read_text())
    plan = json.loads((args.output / "frozen-plan.json").read_text())
    cases = [json.loads(line) for line in (args.output / "frozen-cases.jsonl").read_text().splitlines()]
    scores = defaultdict(list)
    with torch.inference_mode():
        engine = Engine(args.model, protocol)
        for case in cases:
            row, vector = engine.condition(case)
            text = row["generation"]["text"].strip().rstrip("。.!！?？")
            row["profile"] = case["profile"]
            row["standalone_accepted_form"] = text in case["accepted_sense_examples"]
            row["standalone_any_listed_sense"] = text in case["accepted_sense_examples"] + case["competing_sense_examples"]
            row["has_chinese"] = any("\u4e00" <= c <= "\u9fff" for c in text)
            scores[case["profile"]].append(row)
            save_logits(args.output / "logits" / f"{case['profile']}__{case['id']}.npz", {"logits": vector})
            with (args.output / "results.jsonl").open("a") as stream:
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(json.dumps({"profile": case["profile"], "sample": case["id"], "text": row["generation"]["text"]}, ensure_ascii=False), flush=True)
    summaries = [{"profile": profile, "cases": len(values),
                  "standalone_accepted": sum(r["standalone_accepted_form"] for r in values),
                  "standalone_either_sense": sum(r["standalone_any_listed_sense"] for r in values),
                  "chinese_outputs": sum(r["has_chinese"] for r in values)} for profile, values in scores.items()]
    qualified = [r for r in summaries if r["standalone_accepted"] >= plan["minimum_accepted_of_six"] and r["chinese_outputs"] == 6]
    selected = sorted(qualified, key=lambda r: (-r["standalone_accepted"], plan["profile_priority"].index(r["profile"])))[0]["profile"] if qualified else None
    result = {"status": "QUALIFIED" if selected else "NO_QUALIFIED_PROFILE", "selected_profile": selected,
              "profiles": summaries, "training_updates": 0, "heldout_generations": 0,
              "scope": "Prompt development on six existing exploration cases only; not independent semantic validation."}
    (args.output / "summary.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
