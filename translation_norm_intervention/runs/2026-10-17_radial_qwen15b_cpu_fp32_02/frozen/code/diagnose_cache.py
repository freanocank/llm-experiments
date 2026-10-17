"""Bounded precision diagnostic after the BF16 cache-equivalence gate failed."""
from __future__ import annotations

import argparse
import gc
import json
from pathlib import Path

import torch

from model_ops import Engine, distribution_difference, save_logits
from radial_intervention import RadialScale


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--source-run", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--dtypes", nargs="+", choices=["bfloat16", "float16", "float32"], default=["bfloat16", "float16", "float32"])
    parser.add_argument("--cpu-vocab", action="store_true")
    parser.add_argument("--device", choices=["mps", "cpu"], default="mps")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    protocol = json.loads((args.source_run / "frozen/protocol.json").read_text())
    case = json.loads((args.source_run / "frozen/cases.jsonl").read_text().splitlines()[0])
    plan = {"question": "Is the observed cached/full-recompute mismatch precision-sensitive?", "sample": case["id"],
            "dtypes": args.dtypes, "device": args.device, "cpu_vocab": args.cpu_vocab, "conditions": [[None, 1.0], [15, 0.5], [15, 2.0]],
            "prefix": "Canonical correct candidate token IDs, fixed before observing the diagnostic",
            "gate_max_logit_error": protocol["checks"]["cached_uncached_max_logit_error"],
            "training": False, "purpose": "Engineering diagnostic; not a translation-quality comparison"}
    (args.output / "protocol.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n")
    rows = []
    with torch.inference_mode():
        for dtype in plan["dtypes"]:
            settings = {**protocol, "dtype": dtype, "device": args.device, "cpu_vocab": args.cpu_vocab}
            engine = Engine(args.model, settings)
            for layer, alpha in plan["conditions"]:
                current, cache, _ = engine.prefill(case, layer, alpha)
                prefix = case["candidate_ids"]["correct"]
                for count in range(len(prefix) + 1):
                    ids = case["input_ids"] + prefix[:count]
                    if layer is None:
                        full = engine.forward(ids, use_cache=False).logits[0, -1].detach().float().cpu()
                    else:
                        with RadialScale(engine.model.model.layers[layer], case["target_position"], alpha, len(ids)):
                            full = engine.forward(ids, use_cache=False).logits[0, -1].detach().float().cpu()
                    difference = distribution_difference(current, full)
                    key = f"{dtype}_L{layer}_a{alpha}_prefix{count}"
                    save_logits(args.output / "logits" / (key + ".npz"), {"cached": current.numpy(), "uncached": full.numpy()})
                    row = {"dtype": dtype, "layer": layer, "alpha": alpha, "prefix_token_ids": prefix[:count], **difference,
                           "passes_original_gate": difference["max_logit_error"] <= plan["gate_max_logit_error"]}
                    rows.append(row)
                    with (args.output / "results.jsonl").open("a") as stream:
                        stream.write(json.dumps(row, ensure_ascii=False) + "\n")
                    if count < len(prefix):
                        out = engine.forward([prefix[count]], cache)
                        current, cache = out.logits[0, -1].detach().float().cpu(), out.past_key_values
            uses_mps = engine.device.type == "mps"
            del engine
            gc.collect()
            if uses_mps:
                torch.mps.empty_cache()
    summary = {dtype: {"max_error": max(r["max_logit_error"] for r in rows if r["dtype"] == dtype),
                       "all_pass_original_gate": all(r["passes_original_gate"] for r in rows if r["dtype"] == dtype)} for dtype in plan["dtypes"]}
    (args.output / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
