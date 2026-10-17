#!/usr/bin/env python3
"""Score ten complete DeepSeek replicates without selecting per-item winners."""
from collections import Counter
import argparse
import json
import math
from pathlib import Path
import shutil
import statistics

from grpo_client import RewardClient
from run_deepseek_repeat_batch import ROOT, QUEUE, ORIGINAL, RUNS, sha, read, verify_run
from sft_support import write_json, utc


def stats(values):
    return {"mean": statistics.mean(values), "sample_sd": statistics.stdev(values),
            "min": min(values), "max": max(values), "rounds": len(values)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    if out.exists():
        raise ValueError("Use a new score report directory")
    plan = read(QUEUE / "plan.json")
    state = read(QUEUE / "state.json")
    if state["stage"] != "GENERATION_COMPLETE_SCORING_PENDING" or len(state["completed"]) != 10:
        raise ValueError("Ten complete API rounds required; no partial averages")
    old = read(ROOT / "reports/validation-2026-09-22-v2/comparison.local.json")
    old_summary = read(ROOT / "reports/validation-2026-09-22-v2/summary.json")
    old_outputs = [json.loads(x) for x in (ORIGINAL / "outputs/deepseek.local.jsonl").read_text().splitlines()]
    if len(old) != 200 or len(old_outputs) != 200 or any(
        a["segment_id"] != b["segment_id"] or a["group_id"] != b["group_id"]
        or a["deepseek"] != b["raw_text"].strip() for a, b in zip(old, old_outputs)
    ):
        raise ValueError("Original API output and frozen comparison differ")
    if sha(ORIGINAL / "inputs/payloads.local.json") != plan["original_payload_sha256"]:
        raise ValueError("Original exact-payload source changed")
    original_metrics = {metric: old_summary["metrics"][metric]["deepseek"] for metric in ("COMET", "BLEU", "chrF")}
    repeat_rows = []
    receipts = []
    for name in RUNS:
        folder = ROOT / "runs" / name
        receipts.append(verify_run(folder, plan["original_payload_sha256"]))
        rows = [json.loads(x) for x in (folder / "outputs/deepseek.local.jsonl").read_text().splitlines()]
        if any(a["segment_id"] != b["segment_id"] or a["group_id"] != b["group_id"] for a, b in zip(old, rows)):
            raise ValueError(f"Frozen validation identity differs: {name}")
        repeat_rows.append(rows)
    out.mkdir(parents=True)
    write_json(out / "analysis-started.json", {"utc": utc(), "plan_sha256": sha(QUEUE / "plan.json"),
               "batch_state_sha256": sha(QUEUE / "state.json"), "original_run_manifest_sha256": sha(ORIGINAL / "run-manifest.json"),
               "original_comparison_sha256": sha(ROOT / "reports/validation-2026-09-22-v2/comparison.local.json"),
               "run_receipts": receipts})
    client = RewardClient(ROOT, out / "comet_worker.log", "mps")
    round_scores = []
    try:
        for index, rows in enumerate(repeat_rows, 1):
            response = client.request(op="score", lexical_metrics=True,
                samples=[{"src": src["source"], "ref": src["reference"], "mt": row["raw_text"].strip()}
                         for src, row in zip(old, rows)])
            scores = response["scores"]
            if len(scores) != 200 or not all(math.isfinite(x) for x in scores):
                raise ValueError(f"Incomplete or nonfinite COMET: round {index}")
            record = {"round": index, "run": receipts[index - 1]["run"], "COMET": statistics.mean(scores),
                      "BLEU": response["BLEU"], "chrF": response["chrF"],
                      "usage": receipts[index - 1]["usage"],
                      "returned_models": receipts[index - 1]["returned_models"],
                      "fingerprints": receipts[index - 1]["fingerprints"]}
            if not all(math.isfinite(record[metric]) for metric in ("COMET", "BLEU", "chrF")):
                raise ValueError(f"Nonfinite corpus metric: round {index}")
            round_scores.append(record)
            write_json(out / f"round-{index:02d}-scores.local.json", [
                {"segment_id": src["segment_id"], "group_id": src["group_id"],
                 "source": src["source"], "reference": src["reference"],
                 "original_deepseek": src["deepseek"], "new_deepseek": row["raw_text"].strip(),
                 "original_COMET": src["deepseek_COMET"], "new_COMET": score,
                 "same_text_as_original": src["deepseek"] == row["raw_text"].strip()}
                for src, row, score in zip(old, rows, scores)])
            print(json.dumps({"round": index, "COMET": record["COMET"], "BLEU": record["BLEU"],
                              "chrF": record["chrF"]}), flush=True)
    finally:
        client.close()
    exact_per_round = [sum(old_row["deepseek"] == new_row["raw_text"].strip()
                           for old_row, new_row in zip(old, rows)) for rows in repeat_rows]
    fingerprints = Counter(fp for receipt in receipts for fp in receipt["fingerprints"])
    all_usage = {key: sum(r["usage"].get(key, 0) or 0 for r in round_scores)
                 for key in ("prompt_tokens", "completion_tokens", "total_tokens",
                             "prompt_cache_hit_tokens", "prompt_cache_miss_tokens")}
    aggregate = {metric: stats([r[metric] for r in round_scores]) for metric in ("COMET", "BLEU", "chrF")}
    best_local = read(ROOT / "reports/sft-expanded-expanded_depth32-20260923/summary.json")["aggregate_metrics"]
    local_vs_each = {metric: [best_local[metric]["expanded_depth32"] - r[metric] for r in round_scores]
                     for metric in ("COMET", "BLEU", "chrF")}
    summary = {"scope": "EXPLORATORY_SAME_200_DEVELOPMENT_VALIDATION_NOT_FINAL_TEST",
               "new_complete_rounds": 10, "records_per_round": 200,
               "original_round_retained_separately": original_metrics,
               "per_round": round_scores, "ten_round_statistics": aggregate,
               "local_depth32_rank8_minus_each_deepseek_round": local_vs_each,
               "exact_text_matches_to_original_per_round": exact_per_round,
               "model_fingerprints": dict(fingerprints), "total_provider_reported_usage": all_usage,
               "peak_rate_cost_estimate_usd": (all_usage["prompt_cache_miss_tokens"] * .3
                                                + all_usage["prompt_cache_hit_tokens"] * .006
                                                + all_usage["completion_tokens"] * 1.2) / 1e6,
               "billing_note": "Estimate from successful response usage and 2026-09-23 official peak rates; timed-out attempts could be billed and actual rates depend on time/cache.",
               "method": "One complete 200-row corpus COMET/BLEU/chrF score per API round; no per-item best-of selection; arithmetic mean and sample SD across ten rounds.",
               "limitations": ["Moving API alias; returned model/fingerprint archived", "Development set used repeatedly",
                               "Ten API rounds are not ten independent test datasets", "Final test/challenge not used"]}
    write_json(out / "summary.json", summary)
    for name in ("analyze_deepseek_repeats.py", "run_deepseek_repeat_batch.py", "grpo_client.py",
                 "grpo_reward_worker.py", "grpo_rewards.py", "sft_support.py"):
        shutil.copyfile(ROOT / "scripts" / name, out / name)
    write_json(out / "analysis-manifest.json", {"utc": utc(), "files": [
        {"path": path.name, "sha256": sha(path)} for path in sorted(out.iterdir()) if path.is_file()]})
    print(json.dumps({"ten_round_statistics": aggregate, "exact_text_matches": exact_per_round,
                      "usage": all_usage, "fingerprints": dict(fingerprints)}), flush=True)


if __name__ == "__main__":
    main()
