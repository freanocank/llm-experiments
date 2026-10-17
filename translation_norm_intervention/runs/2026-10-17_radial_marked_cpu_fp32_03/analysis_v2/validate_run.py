"""Model-free independent verification of a completed frozen radial study.

Checks arithmetic and saved first-token distributions. Later candidate-token
probabilities are retained measurements, not independently re-inferred here.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

import numpy as np


def load_lines(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def logsoftmax(values):
    values = np.asarray(values, dtype=np.float64)
    maximum = values.max()
    return values - maximum - np.log(np.exp(values - maximum).sum())


def file_hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate(run, tokenizer_path=None):
    protocol = json.loads((run / "frozen/protocol.json").read_text())
    cases = load_lines(run / "frozen/cases.jsonl")
    rows = load_lines(run / "results.jsonl")
    case_map = {case["id"]: case for case in cases}
    errors, checks = [], []

    def check(name, passed, detail=None):
        checks.append({"name": name, "passed": bool(passed), "detail": detail})
        if not passed:
            errors.append(name if detail is None else f"{name}: {detail}")

    check("execution_complete", json.loads((run / "status.json").read_text())["status"] == "complete")
    check("sixty_unique_cases", len(cases) == len(case_map) == 60)
    split_lemmas = {split: {c["lemma"] for c in cases if c["split"] == split} for split in ["exploration", "validation"]}
    check("lemma_disjoint_split", split_lemmas["exploration"].isdisjoint(split_lemmas["validation"]))
    for split, expected in [("exploration", 36), ("validation", 24)]:
        check(f"{split}_case_count", sum(c["split"] == split for c in cases) == expected)
        check(f"{split}_lemmas", split_lemmas[split] == set(protocol[f"{split}_lemmas"]))
    for case in cases:
        begin, end = case["target_char_range"]
        pos = case["target_position"]
        offset = case["offset_mapping"][pos]
        check("prompt_and_alignment", hashlib.sha256(case["prompt"].encode()).hexdigest() == case["prompt_sha256"]
              and case["prompt"][begin:end] == case["lemma"]
              and case["prompt"][offset[0]:offset[1]].strip() == case["lemma"]
              and case["function_position"] < pos < case["readout_position"] == len(case["input_ids"]) - 1,
              case["id"])
    manifest = json.loads((run / "run-manifest.json").read_text())
    repository = run.parents[2]
    for item in manifest["inputs"]:
        path = repository / item["path"]
        check("frozen_input_hash", path.is_file() and path.stat().st_size == item["bytes"]
              and hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"], item["path"])
    tokenized_cases = 0
    if tokenizer_path is not None:
        identity = json.loads((run / "frozen/model-identity.json").read_text())
        for item in identity["weights"] + identity["configuration_files"]:
            path = tokenizer_path / item["name"]
            check("local_model_identity", path.is_file() and path.stat().st_size == item["bytes"]
                  and file_hash(path) == item["sha256"], item["name"])
        from transformers import AutoTokenizer
        tokenizer = AutoTokenizer.from_pretrained(tokenizer_path, local_files_only=True, use_fast=True)
        for case in cases:
            encoded = tokenizer(case["prompt"], add_special_tokens=False, return_offsets_mapping=True)
            check("independent_tokenizer_replay", encoded["input_ids"] == case["input_ids"]
                  and [list(p) for p in encoded["offset_mapping"]] == case["offset_mapping"]
                  and all(tokenizer.encode(case[field], add_special_tokens=False) == case["candidate_ids"][label]
                          for field, label in [("canonical_correct", "correct"), ("canonical_competing", "competing")]), case["id"])
            tokenized_cases += 1

    key = lambda row: (row["sample_id"], row["phase"], row["condition_kind"], row["layer"], row["alpha"])
    keys = [key(row) for row in rows]
    check("no_duplicate_design_cells", len(keys) == len(set(keys)))
    check("no_duplicate_record_ids", len(rows) == len({r["record_id"] for r in rows}))
    expected = set()
    for case in cases:
        sample = case["id"]
        expected.add((sample, "baseline", "clean", None, 1.0))
        if case["lemma"] in {"bank", "bat", "crane"} and sample.endswith("_01"):
            expected.update((sample, "smoke", "target", layer, alpha)
                            for layer in protocol["smoke_layers"] for alpha in protocol["smoke_scales"])
            expected.update((sample, "technical", "terminal_source", 27, alpha) for alpha in [0.5, 2.0])
        if case["split"] == "exploration":
            expected.update((sample, "exploration", "target", layer, alpha)
                            for layer in protocol["exploration_layers"] for alpha in protocol["exploration_scales"])

    selection = json.loads((run / "selection.json").read_text())
    groups = defaultdict(list)
    for row in rows:
        if row["phase"] == "exploration" and row["alpha"] != 1:
            groups[row["layer"], row["alpha"]].append(abs(row["delta_candidate_margin"]))
    ranking = [{"layer": layer, "alpha": alpha, "mean_absolute_delta_margin": float(np.mean(vals)), "cases": len(vals)}
               for (layer, alpha), vals in groups.items()]
    recomputed = []
    for down in [True, False]:
        eligible = [r for r in ranking if (r["alpha"] < 1) == down]
        recomputed.append(sorted(eligible, key=lambda r: (-r["mean_absolute_delta_margin"], r["layer"], r["alpha"]))[0])
    check("selection_recomputed_exploration_only", recomputed == selection["selected"]
          and selection["validation_generations_at_selection"] == 0)
    check("all_35_nonidentity_conditions_ranked", len(groups) == 35 and all(len(v) == 36 for v in groups.values()))
    # The saved digest identifies the exact JSONL prefix before any validation
    # baseline or generation. This also verifies that validation was not appended
    # before selection, rather than trusting a status string alone.
    raw_lines = (run / "results.jsonl").read_bytes().splitlines(keepends=True)
    first_validation = next(i for i, row in enumerate(rows) if row["split"] == "validation")
    prefix = b"".join(raw_lines[:first_validation])
    check("selection_prefix_hash_and_order", hashlib.sha256(prefix).hexdigest() == selection["exploration_records_sha256"]
          and all(row["split"] == "validation" for row in rows[first_validation:]))
    for case in cases:
        if case["split"] == "validation":
            expected.update((case["id"], "validation", kind, setting["layer"], setting["alpha"])
                            for setting in selection["selected"] for kind in ["target", "function_word", "readout"])
    check("complete_exact_design", set(keys) == expected and len(rows) == 1782,
          {"observed": len(rows), "missing": len(expected - set(keys)), "extra": len(set(keys) - expected)})

    baselines = {r["sample_id"]: r for r in rows if r["phase"] == "baseline"}
    baseline_vectors = {}
    max_first_error, max_kl_error, max_sum_error = 0.0, 0.0, 0.0
    for row in rows:
        case, baseline = case_map[row["sample_id"]], baselines[row["sample_id"]]
        arrays = np.load(run / row["logits_file"], allow_pickle=False)
        vector = arrays[row["logits_key"]]
        cell = f"{row['phase']}__{row['condition_kind']}__L{row['layer']}__a{row['alpha']}"
        check("record_vector_binding", row["record_id"] == f"{case['id']}__{cell}"
              and row["logits_file"] == f"logits/{case['id']}/{cell}.npz" and row["logits_key"] == "logits", row["record_id"])
        check("finite_saved_vector", vector.shape == (151936,) and bool(np.isfinite(vector).all()), row["record_id"])
        lp = logsoftmax(vector)
        check("input_and_identity", row["input_ids"] == case["input_ids"] and row["prompt_sha256"] == case["prompt_sha256"]
              and row["dtype"] == protocol["dtype"], row["record_id"])
        for label, candidate in row["candidates"].items():
            scores = candidate["token_logprobs"]
            max_first_error = max(max_first_error, abs(float(lp[candidate["token_ids"][0]]) - scores[0]))
            max_sum_error = max(max_sum_error, abs(sum(scores) - candidate["total_logprob"]),
                                abs(sum(scores) / len(scores) - candidate["mean_logprob"]))
            check("complete_candidate_tokens", candidate["token_ids"] == case["candidate_ids"][label]
                  and len(scores) == len(candidate["token_ids"]) and all(np.isfinite(scores)), row["record_id"])
        correct, other = row["candidates"]["correct"], row["candidates"]["competing"]
        check("margin_arithmetic", abs(row["candidate_margin"] - correct["total_logprob"] + other["total_logprob"]) < 1e-10
              and abs(row["mean_candidate_margin"] - correct["mean_logprob"] + other["mean_logprob"]) < 1e-10, row["record_id"])
        gen = row["generation"]
        eos = manifest["generation"]["eos_token_ids"]
        check("generation_stop_and_lengths", len(gen["token_ids"]) == len(gen["token_logprobs"]) <= protocol["max_new_tokens"]
              and all(np.isfinite(gen["token_logprobs"]))
              and ((gen["stop_reason"] == "eos" and gen["token_ids"][-1] in eos)
                   or (gen["stop_reason"] == "length_cap" and len(gen["token_ids"]) == protocol["max_new_tokens"]
                       and gen["token_ids"][-1] not in eos)), row["record_id"])
        check("greedy_first_token", gen["token_ids"][0] == int(vector.argmax()), row["record_id"])
        max_first_error = max(max_first_error, abs(float(lp[gen["token_ids"][0]]) - gen["token_logprobs"][0]))
        if row["phase"] == "baseline":
            baseline_vectors[row["sample_id"]] = vector.copy()
        else:
            original = baseline_vectors[row["sample_id"]]
            a = logsoftmax(original)
            measured_kl = float((np.exp(a) * (a - lp)).sum())
            max_kl_error = max(max_kl_error, abs(measured_kl - row["distribution_vs_baseline"]["kl_clean_to_changed"]))
            check("first_distribution_max_and_argmax", abs(float(np.max(np.abs(original - vector))) - row["distribution_vs_baseline"]["max_logit_error"]) < 1e-7
                  and row["distribution_vs_baseline"]["argmax_changed"] == (int(original.argmax()) != int(vector.argmax())), row["record_id"])
            check("paired_deltas_and_output", abs(row["delta_candidate_margin"] - row["candidate_margin"] + baseline["candidate_margin"]) < 1e-10
                  and abs(row["delta_mean_candidate_margin"] - row["mean_candidate_margin"] + baseline["mean_candidate_margin"]) < 1e-10
                  and row["output_changed"] == (gen["token_ids"] != baseline["generation"]["token_ids"]), row["record_id"])
            if row["reused_baseline"] or row["alpha"] == 1:
                check("identity_vector_and_output", np.array_equal(original, vector) and gen == baseline["generation"]
                      and row["candidates"] == baseline["candidates"], row["record_id"])
            if not row["reused_baseline"]:
                hook = row["hook"]
                expected_position = {"function_word": case["function_position"], "readout": case["readout_position"]}.get(row["condition_kind"], case["target_position"])
                check("one_shot_radial_geometry", hook["interventions"] == hook["hook_calls"] == 1
                      and hook["position"] == row["intervened_position"] == expected_position
                      and hook["sequence_length"] == len(case["input_ids"]) and hook["scale"] == row["alpha"]
                      and abs(hook["norm_ratio"] / row["alpha"] - 1) <= protocol["checks"]["norm_ratio_relative_error"]
                      and hook["cosine_before_after"] >= protocol["checks"]["minimum_cosine"], row["record_id"])
        arrays.close()
    check("first_token_logprobs_recomputed", max_first_error < 1e-9, max_first_error)
    check("candidate_sum_mean_recomputed", max_sum_error < 1e-10, max_sum_error)
    check("first_distribution_kl_recomputed", max_kl_error < 1e-9, max_kl_error)
    check("identity_reuse_explicit", sum(r["reused_baseline"] for r in rows) == 252)
    technical = json.loads((run / "technical-checks.json").read_text())
    runtime = json.loads((run / "runtime.json").read_text())
    check("runtime_scope", runtime["training_updates"] == runtime["model_downloads"] == 0
          and runtime["dtype"] == protocol["dtype"] and runtime["device"] == protocol["device"]
          and runtime["forward_calls"] == json.loads((run / "status.json").read_text())["forward_calls"])
    journal = load_lines(run / "technical-checks.jsonl")
    check("technical_journal_complete_and_pass", technical["status"] == "PASS" and technical["checks"] == journal
          and all(c["passed"] for c in journal))
    if protocol.get("taskability_gate"):
        task = json.loads((run / "taskability.json").read_text())
        exploratory_baselines = [r for r in rows if r["phase"] == "baseline" and r["split"] == "exploration"]
        maximum = protocol["taskability_gate"]["maximum_characters"]
        compact = [r["generation"]["text"].strip(" \n\t\r。.!！?？\"'“”‘’") for r in exploratory_baselines]
        count = sum(1 <= len(text) <= maximum and all("\u4e00" <= c <= "\u9fff" for c in text) for text in compact)
        check("task_form_gate_recomputed", task["status"] == "QUALIFIED" and task["chinese_short_answers"] == count
              and count >= protocol["taskability_gate"]["minimum_exploration_passes"])
        check("qualification_precedes_all_interventions", len(exploratory_baselines) == 36
              and rows[:36] == exploratory_baselines and journal[0]["name"] == "baseline_taskability_before_interventions"
              and task["validation_generations"] == task["interventions_at_qualification"] == 0)
    traces = [json.loads(p.read_text()) for p in sorted((run / "traces").glob("*.json"))]
    check("twelve_complete_module_traces", len(traces) == 12 and all(len(t["measurements"]) == 510 for t in traces))
    check("trace_causal_prefix_unchanged", all(m["causal_prefix_max_error"] == 0 for t in traces for m in t["measurements"]))
    check("finite_trace_geometry", all(all(np.isfinite(m[k]) for k in ["norm_ratio", "cosine", "l2_difference", "max_abs_difference"])
          and m["norm_ratio"] > 0 and abs(m["cosine"]) <= 1 + 1e-12 for t in traces for m in t["measurements"]))
    probes = load_lines(run / "prefix-probes.jsonl")
    check("shared_prefix_equivalence", len(probes) == 12 and all(p["probe"] and all(
        row["cached_vs_reapplied_uncached_max_error"] <= protocol["checks"]["cached_uncached_max_logit_error"]
        for row in p["probe"]) for p in probes))
    return {"status": "FAIL" if errors else "PASS", "scope": "Independent model-free design, frozen inputs, saved first-token distributions and score arithmetic; no new inference or human semantic assessment.",
            "records": len(rows), "phases": dict(Counter(r["phase"] for r in rows)), "checks": len(checks),
            "limits": ["Only first-token probabilities and KL are independently recomputed from full saved logits.",
                       "Subsequent candidate/generation probabilities remain measured model outputs, covered by bounded runtime cache checks.",
                       "Automatic accepted-form matching does not validate translation quality."],
            "errors": errors, "max_first_logprob_error": max_first_error, "max_candidate_arithmetic_error": max_sum_error,
            "max_kl_error": max_kl_error, "technical_checks": len(journal), "tokenizer_replay_cases": tokenized_cases,
            "local_model_identity_rechecked": tokenizer_path is not None, "selected": selection["selected"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--tokenizer", type=Path, help="Optional local model directory: hash-check weights/config and replay all frozen tokenizations without loading weights.")
    args = parser.parse_args()
    report = validate(args.run.resolve(), args.tokenizer)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as stream:
        stream.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(report, ensure_ascii=False))
    raise SystemExit(report["status"] != "PASS")


if __name__ == "__main__":
    main()
