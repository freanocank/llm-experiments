"""Capture full selected-position vectors and layerwise KV changes in one fixed case.

Companion measurement only: never used for condition selection or validation
semantic scoring. Executes the already frozen run's engine and trace modules.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import torch


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.run = args.run.resolve()
    plan = json.loads((args.output / "frozen-plan.json").read_text())
    if (args.output / "summary.json").exists() or (args.output / "vectors").exists():
        raise FileExistsError("Use a new companion measurement directory")
    if json.loads((args.run / "status.json").read_text())["status"] != "complete":
        raise ValueError("Wait for the original study to finish before companion inference")
    sys.path.insert(0, str(args.run / "frozen/code"))
    from model_ops import Engine, cache_arrays, save_logits
    from radial_intervention import RadialScale
    from trace_ops import Capture, compare_snapshots
    protocol = json.loads((args.run / "frozen/protocol.json").read_text())
    case = next(json.loads(line) for line in (args.run / "frozen/cases.jsonl").read_text().splitlines()
                if json.loads(line)["id"] == plan["sample_id"])
    measured = [json.loads(line) for line in (args.run / "results.jsonl").read_text().splitlines()]
    clean, kv_clean, comparisons, cache_rows, checks = None, None, [], [], []
    positions = [case["target_position"], case["target_position"] - 1, case["readout_position"]]
    with torch.inference_mode():
        engine = Engine(args.model, protocol)
        for alpha in plan["scales_including_clean"]:
            hook = None if alpha == 1 else RadialScale(engine.model.model.layers[plan["layer"]], case["target_position"], alpha, len(case["input_ids"]))
            from contextlib import nullcontext
            with hook if hook else nullcontext():
                with Capture(engine.model) as capture:
                    output = engine.forward(case["input_ids"])
            values = capture.values
            logits = output.logits[0, -1].detach().float().cpu().numpy()
            cache = [(k.detach().float().cpu().numpy().copy(), v.detach().float().cpu().numpy().copy())
                     for k, v in cache_arrays(output.past_key_values)]
            arrays = {"logits": logits, **{node.replace(":", "_"): value[0, positions].numpy() for node, value in values.items()}}
            for layer, pair in enumerate(cache):
                for kind, value in zip(["keys", "values"], pair):
                    arrays[f"cache_{layer}_{kind}"] = value
            save_logits(args.output / "vectors" / f"alpha_{alpha}.npz", arrays)
            reference = next(r for r in measured if r["sample_id"] == case["id"] and
                             ((alpha == 1 and r["phase"] == "baseline") or
                              (alpha != 1 and r["phase"] == "smoke" and r["layer"] == plan["layer"] and r["alpha"] == alpha)))
            with np.load(args.run / reference["logits_file"], allow_pickle=False) as saved:
                error = float(np.max(np.abs(logits - saved[reference["logits_key"]])))
            checks.append({"name": "fresh_capture_matches_primary_logits_exactly", "alpha": alpha, "max_error": error, "passed": error == 0})
            if alpha == 1:
                clean, kv_clean = values, cache
            else:
                geometry = compare_snapshots(case, clean, values)
                comparisons.append({"alpha": alpha, "measurements": geometry})
                checks.append({"name": "module_causal_prefix_unchanged", "alpha": alpha,
                               "passed": all(row["causal_prefix_max_error"] == 0 for row in geometry)})
                for layer, (a, b) in enumerate(zip(kv_clean, cache)):
                    for kind, original, changed in zip(["keys", "values"], a, b):
                        difference = np.abs(original - changed)
                        record = {"alpha": alpha, "layer": layer, "kind": kind,
                                  "all_positions_max_error": float(difference.max()),
                                  "causal_prefix_max_error": float(difference[:, :, :case["target_position"]].max())}
                        for role, pos in zip(["source", "previous", "readout"], positions):
                            record[f"{role}_max_error"] = float(difference[:, :, pos].max())
                        cache_rows.append(record)
                checks.append({"name": "kv_causal_prefix_unchanged", "alpha": alpha,
                               "passed": all(row["causal_prefix_max_error"] == 0 for row in cache_rows if row["alpha"] == alpha)})
    (args.output / "module-comparisons.json").write_text(json.dumps(comparisons, ensure_ascii=False, indent=2) + "\n")
    (args.output / "cache-comparisons.json").write_text(json.dumps(cache_rows, ensure_ascii=False, indent=2) + "\n")
    summary = {"status": "PASS" if all(c["passed"] for c in checks) else "FAIL", "sample_id": case["id"],
               "layer": plan["layer"], "model": protocol["model_id"], "device": protocol["device"], "dtype": protocol["dtype"],
               "module_vector_positions_in_order": {"source": positions[0], "previous": positions[1], "readout": positions[2]},
               "module_arrays": "Each module array contains full hidden vectors at the three ordered positions; all-position KV arrays are also saved.",
               "first_source_kv_layer_above_1e_6": {str(alpha): min((r["layer"] for r in cache_rows if r["alpha"] == alpha and r["source_max_error"] > 1e-6), default=None) for alpha in [0.5, 2.0]},
               "checks": checks, "training_updates": 0, "forward_calls": engine.forward_calls,
               "scope": "One fixed first starter case, L15 alpha0.5/2.0. Companion mechanism measurement; not additional independent semantic evidence.",
               "primary_results_sha256": hashlib.sha256((args.run / "results.jsonl").read_bytes()).hexdigest()}
    (args.output / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(summary, ensure_ascii=False))
    if summary["status"] != "PASS":
        raise AssertionError("Companion measurement did not reproduce the primary run")


if __name__ == "__main__":
    main()
