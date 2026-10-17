"""Freeze revised task prompts, a format gate and fresh held-out lemmas."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil

from transformers import AutoTokenizer

from case_alignment import marked_case


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-run", type=Path, required=True)
    parser.add_argument("--decision", type=Path, required=True)
    parser.add_argument("--groups", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--run", type=Path, required=True)
    args = parser.parse_args()
    if args.run.exists():
        raise FileExistsError(args.run)
    decision = json.loads(args.decision.read_text())
    old = [json.loads(line) for line in (args.source_run / "frozen/cases.jsonl").read_text().splitlines()]
    cases = [c for c in old if c["split"] == "exploration"]
    # Development-only synonym coverage corrections; old frozen cases untouched.
    for case in cases:
        if case["lemma"] == "bank" and case["sense"] == "river":
            case["accepted_sense_examples"].append("堤岸")
        if case["lemma"] == "bank" and case["sense"] == "finance":
            case["competing_sense_examples"].append("堤岸")
        if case["lemma"] == "bat" and case["sense"] == "sport":
            case["accepted_sense_examples"].append("棒")
        if case["lemma"] == "bat" and case["sense"] == "animal":
            case["competing_sense_examples"].append("棒")
    groups = json.loads(args.groups.read_text())
    for lemma, sense, correct, competing, accepted, rejected, sentences in groups:
        for index, source in enumerate(sentences, 1):
            cases.append({"id": f"{lemma}_{sense}_{index:02d}", "lemma": lemma, "sense": sense,
                          "source": source, "canonical_correct": correct, "canonical_competing": competing,
                          "accepted_sense_examples": accepted, "competing_sense_examples": rejected,
                          "split": "validation", "provenance": "assistant-authored synthetic case; not human-certified gold"})
    assert len(cases) == 60 and len({c["id"] for c in cases}) == 60
    exploration = {c["lemma"] for c in cases if c["split"] == "exploration"}
    validation = {c["lemma"] for c in cases if c["split"] == "validation"}
    assert len(exploration) == 6 and len(validation) == 4 and exploration.isdisjoint(validation)
    assert validation.isdisjoint({c["lemma"] for c in old if c["split"] == "validation"})
    tokenizer = AutoTokenizer.from_pretrained(args.model, local_files_only=True, use_fast=True)
    rows = [marked_case(tokenizer, case, decision["instruction"], decision["selected_profile"]) for case in cases]
    protocol = json.loads((args.source_run / "frozen/protocol.json").read_text())
    protocol.update(run_id=args.run.name, protocol_version=2, model_path_local=str(args.model),
                    upstream_revision="989aa7980e4cf806f80c7fef2b1adb7bc71aa306",
                    prompt_profile=decision["selected_profile"], validation_lemmas=["mouse", "palm", "date", "club"],
                    taskability_gate={"minimum_exploration_passes": 30, "maximum_characters": 8,
                                      "definition": "Strip outer spaces/quotes/terminal punctuation; require1-8 CJK characters only. This is a form proxy, not a correctness gate; retain all36cases."})
    frozen = args.run / "frozen"
    (frozen / "code").mkdir(parents=True)
    (frozen / "cases.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    (frozen / "protocol.json").write_text(json.dumps(protocol, ensure_ascii=False, indent=2) + "\n")
    shutil.copy2(args.decision, frozen / "prompt-development-decision.json")
    shutil.copy2(args.groups, frozen / "validation-groups.json")
    for name in ["experiment_spec.md", "starter_cases.jsonl", "model-identity.json", "fallback-amendment.json"]:
        shutil.copy2(args.source_run / "frozen" / name, frozen / name)
    receipt = Path(__file__).parent / "diagnostics/upstream-identity-20261017.json"
    upstream = json.loads(receipt.read_text())
    assert upstream["all_match"]
    identity = json.loads((frozen / "model-identity.json").read_text())
    identity["upstream_revision"] = upstream["upstream_revision"]
    identity["upstream_revision_note"] = "All used weight/config/tokenizer file identities matched this pinned upstream revision before the revised run."
    (frozen / "model-identity.json").write_text(json.dumps(identity, ensure_ascii=False, indent=2) + "\n")
    shutil.copy2(receipt, frozen / "upstream-verification.json")
    for name in ["radial_intervention.py", "model_ops.py", "trace_ops.py", "run_experiment.py", "prepare_run.py",
                 "prepare_marked_run.py", "case_alignment.py", "test_radial_intervention.py", "test_run_persistence.py", "test_taskability_gate.py"]:
        shutil.copy2(Path(__file__).with_name(name), frozen / "code" / name)
    (args.run / "status.json").write_text(json.dumps({"status": "prepared", "cases": 60, "model_runs": 0}, indent=2) + "\n")
    print(json.dumps({"run": str(args.run), "cases": 60, "exploration": 36, "fresh_validation": 24,
                      "validation_lemmas": sorted(validation), "all_targets_single_token": True}))


if __name__ == "__main__":
    main()
