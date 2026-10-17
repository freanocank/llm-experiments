#!/usr/bin/env python3
"""Exploratory module gap for the selected Qwen arm versus 10 complete API rounds."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean


ROOT = Path(__file__).resolve().parents[1]


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def describe(rows: list[dict]) -> dict:
    diffs = [r["qwen_minus_deepseek_mean_comet"] for r in rows]
    return {
        "records": len(rows),
        "qwen_minus_deepseek_mean_comet": mean(diffs),
        "qwen_higher": sum(x > 1e-6 for x in diffs),
        "near_tie": sum(abs(x) <= 1e-6 for x in diffs),
        "qwen_lower": sum(x < -1e-6 for x in diffs),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        raise SystemExit("Use a new immutable report directory")
    local_path = ROOT / "reports/sft-expanded-expanded_depth32-20260923/comparison.local.json"
    train_path = ROOT / "data/prepared/ek2-expanded-sft-v1/canonical/train_sft.jsonl"
    valid_path = ROOT / "data/prepared/ek2-expanded-sft-v1/canonical/valid.jsonl"
    score_dir = ROOT / "reports/deepseek-repeat-scores-20260923"
    score_paths = [score_dir / f"round-{i:02d}-scores.local.json" for i in range(1, 11)]
    score_summary_path = score_dir / "summary.json"
    local = read_json(local_path)
    train = read_jsonl(train_path)
    valid = read_jsonl(valid_path)
    repeats = [read_json(path) for path in score_paths]
    scored = read_json(score_summary_path)
    if len(local) != 200 or len(valid) != 200 or len(train) != 6463:
        raise ValueError("Unexpected dataset size")
    if any(len(rows) != 200 for rows in repeats):
        raise ValueError("Incomplete repeat round")
    if [r["segment_id"] for r in local] != [r["segment_id"] for r in valid]:
        raise ValueError("Local validation IDs changed")
    result_rows = []
    for i, a in enumerate(local):
        if a["source"] != valid[i]["source"] or a["reference"] != valid[i]["target"]:
            raise ValueError(f"Frozen validation text changed at {i}")
        scores = []
        for round_rows in repeats:
            b = round_rows[i]
            if (b["segment_id"], b["source"], b["reference"], b["original_deepseek"]) != (
                a["segment_id"], a["source"], a["reference"], a["deepseek"]
            ):
                raise ValueError(f"Repeat identity changed at {i}")
            if not b["new_deepseek"] or not math.isfinite(b["new_COMET"]):
                raise ValueError(f"Unscored repeat at {i}")
            scores.append(b["new_COMET"])
        if not math.isfinite(a["expanded_depth32_COMET"]):
            raise ValueError(f"Invalid local COMET at {i}")
        result_rows.append({
            "segment_id": a["segment_id"], "key": a["key"], "module": a["module"],
            "source_words": a["source_words"], "group_id": a["group_id"],
            "qwen_comet": a["expanded_depth32_COMET"],
            "deepseek_ten_mean_comet": mean(scores),
            "qwen_minus_deepseek_mean_comet": a["expanded_depth32_COMET"] - mean(scores),
        })
    for j, round_rows in enumerate(repeats):
        if abs(mean(r["new_COMET"] for r in round_rows) - scored["per_round"][j]["COMET"]) > 1e-12:
            raise ValueError("Repeat summary differs")
    if abs(mean(r["deepseek_ten_mean_comet"] for r in result_rows) - scored["ten_round_statistics"]["COMET"]["mean"]) > 1e-12:
        raise ValueError("Ten-round mean differs")
    modules = defaultdict(list)
    lengths = defaultdict(list)
    for r in result_rows:
        modules[r["module"]].append(r)
        n = r["source_words"]
        lengths["01-10" if n <= 10 else "11-25" if n <= 25 else "26+"].append(r)
    counts = Counter(r["module"] for r in train)
    sources = [local_path, train_path, valid_path, score_summary_path, *score_paths]
    report = {
        "scope": "EXPLORATORY_SAME_DEVELOPMENT_VALIDATION_NO_HUMAN_VERDICT",
        "sources": {str(path.relative_to(ROOT)): digest(path) for path in sources},
        "overall": describe(result_rows),
        "modules": {k: describe(v) | {"train_rows": counts[k]} for k, v in sorted(modules.items())},
        "source_word_bins": {k: describe(v) for k, v in sorted(lengths.items())},
        "worst_qwen_minus_deepseek_mean_ids": sorted(result_rows, key=lambda r:r["qwen_minus_deepseek_mean_comet"])[:15],
        "limitations": ["COMET is not human judgment", "Module roles are rule-based", "Repeated API outputs are not independent datasets", "Development set used repeatedly", "Final test and challenge not used"],
    }
    output.mkdir(parents=True)
    destination = output / "summary.json"
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output / "manifest.json").write_text(json.dumps({
        "report_sha256": digest(destination),
        "analysis_source_sha256": digest(Path(__file__)),
        "input_hashes": report["sources"],
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(destination), "rows": len(result_rows),
                      "overall_gap": report["overall"]["qwen_minus_deepseek_mean_comet"]}))


if __name__ == "__main__":
    main()
