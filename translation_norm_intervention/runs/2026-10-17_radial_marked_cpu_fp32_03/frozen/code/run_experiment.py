"""Run a frozen, offline radial-scaling experiment; refuse to overwrite results."""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import torch
import transformers

from model_ops import Engine, cache_arrays, distribution_difference, save_logits
from trace_ops import compare_snapshots, shared_prefix_probe, snapshots


ROOT = Path(__file__).resolve().parent
REPOSITORY = ROOT.parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def utc():
    return datetime.now(timezone.utc).isoformat()


def chinese_short_answer(text, maximum_characters=8):
    compact = text.strip(" \n\t\r。.!！?？\"'“”‘’")
    return 1 <= len(compact) <= maximum_characters and all("\u4e00" <= char <= "\u9fff" for char in compact)


class Run:
    def __init__(self, run, model):
        self.run = run
        self.protocol = json.loads((run / "frozen/protocol.json").read_text())
        self.cases = [json.loads(line) for line in (run / "frozen/cases.jsonl").read_text().splitlines()]
        if (run / "results.jsonl").exists():
            raise FileExistsError("Use a new run directory; results are immutable")
        self.started = time.monotonic()
        self.rows = []
        self.baselines = {}
        self.baseline_logits = {}
        self.checks = []
        self.logits = {}
        self.model_path = model
        self.write_status("loading_model")
        self.engine = Engine(model, self.protocol)
        self.write_status("technical_checks")

    def write_status(self, phase, **extra):
        state = {"status": "running", "phase": phase, "updated_utc": utc(),
                 "records": len(getattr(self, "rows", [])), "elapsed_seconds": round(time.monotonic() - self.started, 2), **extra}
        (self.run / "status.json").write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n")
        print(json.dumps(state, ensure_ascii=False), flush=True)

    def check(self, name, passed, **details):
        item = {"name": name, "passed": bool(passed), **details}
        self.checks.append(item)
        with (self.run / "technical-checks.jsonl").open("a") as stream:
            stream.write(json.dumps(item, ensure_ascii=False) + "\n")
        if not passed:
            (self.run / "technical-checks.json").write_text(json.dumps({"status": "FAIL", "checks": self.checks}, ensure_ascii=False, indent=2) + "\n")
            raise AssertionError((name, details))

    def append(self, case, record, vector, phase, kind="target", reused=False):
        key = f"{phase}__{kind}__L{record['layer']}__a{record['alpha']}"
        relative = f"logits/{case['id']}/{key}.npz"
        save_logits(self.run / relative, {"logits": vector})
        record.update({"record_id": f"{case['id']}__{key}", "phase": phase, "condition_kind": kind,
                       "reused_baseline": reused, "logits_file": relative, "logits_key": "logits"})
        self.rows.append(record)
        with (self.run / "results.jsonl").open("a") as stream:
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")

    def flush_logits(self, case):
        # Each vector is persisted before its JSONL record, including failures.
        return None

    def baseline(self, case):
        if case["id"] not in self.baselines:
            record, vector = self.engine.condition(case)
            self.baselines[case["id"]] = record
            self.baseline_logits[case["id"]] = vector
            self.append(case, record.copy(), vector, "baseline", "clean")
        return self.baselines[case["id"]], self.baseline_logits[case["id"]]

    def condition(self, case, layer, alpha, phase, kind="target", position=None, reuse_identity=False):
        baseline, original = self.baseline(case)
        reused = reuse_identity and alpha == 1.0
        if reused:
            record = json.loads(json.dumps(baseline))
            record.update({"layer": layer, "alpha": alpha, "hook": None})
            vector = original.copy()
        else:
            record, vector = self.engine.condition(case, layer, alpha, position)
            log = record["hook"]
            self.check("single_radial_application", log["interventions"] == 1 and log["hook_calls"] == 1, sample=case["id"], phase=phase, layer=layer, alpha=alpha)
            self.check("radial_geometry", abs(log["norm_ratio"] / alpha - 1) <= self.protocol["checks"]["norm_ratio_relative_error"] and log["cosine_before_after"] >= self.protocol["checks"]["minimum_cosine"], sample=case["id"], phase=phase, norm_ratio=log["norm_ratio"], cosine=log["cosine_before_after"])
        delta = distribution_difference(torch.from_numpy(original), torch.from_numpy(vector))
        record.update({"distribution_vs_baseline": delta,
                       "delta_candidate_margin": record["candidate_margin"] - baseline["candidate_margin"],
                       "delta_mean_candidate_margin": record["mean_candidate_margin"] - baseline["mean_candidate_margin"],
                       "output_changed": record["generation"]["token_ids"] != baseline["generation"]["token_ids"]})
        self.append(case, record, vector, phase, kind, reused)
        return record, vector

    def taskability(self):
        gate = self.protocol["taskability_gate"]
        exploratory = [case for case in self.cases if case["split"] == "exploration"]
        observations = []
        for case in exploratory:
            baseline, _ = self.baseline(case)
            text = baseline["generation"]["text"]
            observations.append({"sample_id": case["id"], "text": text,
                                 "chinese_short_answer": chinese_short_answer(text, gate["maximum_characters"])})
        count = sum(row["chinese_short_answer"] for row in observations)
        report = {"status": "QUALIFIED" if count >= gate["minimum_exploration_passes"] else "FAIL",
                  "exploration_cases": len(exploratory), "chinese_short_answers": count,
                  "validation_generations": 0, "interventions_at_qualification": 0,
                  "criterion": gate, "observations": observations,
                  "limit": "This is a short Chinese-output proxy, not a semantic correctness or word-segmentation certification. All cases remain in the design."}
        (self.run / "taskability.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        self.check("baseline_taskability_before_interventions", report["status"] == "QUALIFIED",
                   chinese_short_answers=count, total=len(exploratory), minimum=gate["minimum_exploration_passes"])
        self.write_status("task_qualified", chinese_short_answers=count, exploratory_baselines=len(exploratory))

    def smoke(self):
        smoke_cases = [case for case in self.cases if case["lemma"] in {"bank", "bat", "crane"} and case["id"].endswith("_01")]
        for case in smoke_cases:
            baseline, vector = self.baseline(case)
            repeated, repeated_vector = self.engine.condition(case)
            self.check("repeated_clean_baseline", np.array_equal(vector, repeated_vector) and baseline["generation"] == repeated["generation"] and baseline["candidates"] == repeated["candidates"], sample=case["id"])
            for layer in self.protocol["smoke_layers"]:
                for alpha in self.protocol["smoke_scales"]:
                    record, modified = self.condition(case, layer, alpha, "smoke")
                    if alpha == 1:
                        self.check("identity_equals_no_hook", np.array_equal(vector, modified) and record["generation"] == baseline["generation"] and record["candidates"] == baseline["candidates"], sample=case["id"], layer=layer)
            for layer, alpha in [(None, 1.0), (15, 0.5), (15, 2.0)]:
                first, cache, _ = self.engine.prefill(case, layer, alpha)
                before = [(a.clone(), b.clone()) for a, b in cache_arrays(cache)]
                for name, ids in case["candidate_ids"].items():
                    cached = self.engine.score_cached(first, cache, ids)
                    uncached, _ = self.engine.score_uncached(case, ids, layer, alpha)
                    error = max(abs(a - b) for a, b in zip(cached["token_logprobs"], uncached["token_logprobs"]))
                    self.check("cached_candidate_vs_uncached", error <= self.protocol["checks"]["cached_uncached_max_logprob_error"], sample=case["id"], candidate=name, layer=layer, alpha=alpha, max_error=error)
                self.engine.generate_cached(first, cache)
                self.check("kv_branches_do_not_mutate_prefill", all(torch.equal(a, aa) and torch.equal(b, bb) for (a, b), (aa, bb) in zip(before, cache_arrays(cache))), sample=case["id"], layer=layer, alpha=alpha)
            clean_trace, _ = snapshots(self.engine, case)
            for alpha in [0.5, 2.0]:
                changed_trace, _ = snapshots(self.engine, case, 15, alpha)
                geometry = compare_snapshots(case, clean_trace, changed_trace)
                self.check("causal_prefix_unchanged", max(row["causal_prefix_max_error"] for row in geometry) == 0.0, sample=case["id"], alpha=alpha)
                path = self.run / "traces" / f"{case['id']}__L15__a{alpha}.json"
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps({"sample_id": case["id"], "layer": 15, "alpha": alpha, "measurements": geometry}, ensure_ascii=False) + "\n")
                prefix = [t for t in baseline["generation"]["token_ids"] if t not in self.engine.eos_ids][:4]
                probe = shared_prefix_probe(self.engine, case, prefix, 15, alpha)
                with (self.run / "prefix-probes.jsonl").open("a") as stream:
                    stream.write(json.dumps({"sample_id": case["id"], "layer": 15, "alpha": alpha, "probe": probe}, ensure_ascii=False) + "\n")
                self.check("fixed_prefix_cache_recompute_equivalence", max(row["cached_vs_reapplied_uncached_max_error"] for row in probe) <= self.protocol["checks"]["cached_uncached_max_logit_error"], sample=case["id"], alpha=alpha, errors=[row["cached_vs_reapplied_uncached_max_error"] for row in probe])
                terminal, _ = self.condition(case, 27, alpha, "technical", "terminal_source")
                self.check("terminal_source_negative_control", not terminal["output_changed"] and terminal["distribution_vs_baseline"]["max_logit_error"] <= self.protocol["checks"]["cached_uncached_max_logit_error"], sample=case["id"], alpha=alpha, max_error=terminal["distribution_vs_baseline"]["max_logit_error"])
            self.flush_logits(case)
            self.write_status("smoke", completed_sample=case["id"])
        self.write_status("smoke_complete", nominal_smoke_cells=54)

    def exploration(self):
        for case in [c for c in self.cases if c["split"] == "exploration"]:
            for layer in self.protocol["exploration_layers"]:
                for alpha in self.protocol["exploration_scales"]:
                    self.condition(case, layer, alpha, "exploration", reuse_identity=True)
            self.flush_logits(case)
            self.write_status("exploration", completed_sample=case["id"])
        groups = defaultdict(list)
        for row in self.rows:
            if row["phase"] == "exploration" and row["alpha"] != 1:
                groups[row["layer"], row["alpha"]].append(abs(row["delta_candidate_margin"]))
        ranking = [{"layer": layer, "alpha": alpha, "mean_absolute_delta_margin": float(np.mean(values)), "cases": len(values)} for (layer, alpha), values in groups.items()]
        selected = []
        for down in [True, False]:
            candidates = [r for r in ranking if (r["alpha"] < 1) == down]
            selected.append(sorted(candidates, key=lambda r: (-r["mean_absolute_delta_margin"], r["layer"], r["alpha"]))[0])
        selection = {"status": "FROZEN_BEFORE_VALIDATION_GENERATION", "created_utc": utc(), "rule": self.protocol["selection"], "selected": selected, "ranking": ranking,
                     "exploration_records_sha256": sha(self.run / "results.jsonl"), "validation_generations_at_selection": 0}
        (self.run / "selection.json").write_text(json.dumps(selection, ensure_ascii=False, indent=2) + "\n")
        self.write_status("selection_frozen", selected=selected)
        return selected

    def validation(self, selected):
        for case in [c for c in self.cases if c["split"] == "validation"]:
            for setting in selected:
                for kind, position in [("target", case["target_position"]), ("function_word", case["function_position"]), ("readout", case["readout_position"])]:
                    self.condition(case, setting["layer"], setting["alpha"], "validation", kind, position)
            self.flush_logits(case)
            self.write_status("validation", completed_sample=case["id"])

    def finish(self):
        (self.run / "technical-checks.json").write_text(json.dumps({"status": "PASS", "checks": self.checks}, ensure_ascii=False, indent=2) + "\n")
        self.write_status("complete", forward_calls=self.engine.forward_calls)
        state = json.loads((self.run / "status.json").read_text())
        state["status"] = "complete"
        (self.run / "status.json").write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n")
        (self.run / "runtime.json").write_text(json.dumps({"python": sys.version, "platform": platform.platform(), "torch": torch.__version__, "transformers": transformers.__version__,
                                                         "dtype": self.protocol["dtype"], "device": self.protocol["device"], "cpu_vocab": bool(self.protocol.get("cpu_vocab")), "attention": "eager", "training_updates": 0, "model_downloads": 0,
                                                         "generation_config": self.engine.model.generation_config.to_dict(), "forward_calls": self.engine.forward_calls,
                                                         "mps_driver_allocated_bytes_at_finish": torch.mps.driver_allocated_memory() if self.engine.device.type == "mps" else None, "completed_utc": utc()}, ensure_ascii=False, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    args = parser.parse_args()
    try:
        with torch.inference_mode():
            run = Run(args.run, args.model)
            if run.protocol.get("taskability_gate"):
                run.taskability()
            run.smoke()
            selected = run.exploration()
            run.validation(selected)
            run.finish()
    except Exception as error:
        state = {"status": "failed", "error": str(error), "updated_utc": utc()}
        (args.run / "failure.json").write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n")
        (args.run / "status.json").write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n")
        raise


if __name__ == "__main__":
    main()
