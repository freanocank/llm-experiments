#!/usr/bin/env python3
"""Read-only exploratory gap audit over the same frozen 200 validation items."""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/validation-gap-diagnostics-20260923"
SOURCES = {
    "D": ROOT / "reports/metricx-grpo-d-20260923/comparison.local.json",
    "expanded_fresh": ROOT / "reports/sft-expanded-expanded_fresh-20260923/comparison.local.json",
    "expanded_continue": ROOT / "reports/sft-expanded-expanded_continue-20260923/comparison.local.json",
}
TRAIN = ROOT / "data/prepared/ek2-expanded-sft-v1/canonical/train_sft.jsonl"
VALID = ROOT / "data/prepared/ek2-expanded-sft-v1/canonical/valid.jsonl"


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def summary(values: list[float]) -> dict:
    return {
        "n": len(values),
        "mean_delta_comet": mean(values),
        "positive": sum(x > 1e-6 for x in values),
        "tie": sum(abs(x) <= 1e-6 for x in values),
        "negative": sum(x < -1e-6 for x in values),
    }


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def main() -> None:
    data = {arm: json.loads(path.read_text()) for arm, path in SOURCES.items()}
    valid = load_jsonl(VALID)
    ids = [x["segment_id"] for x in valid]
    assert len(ids) == len(set(ids)) == 200
    reference = {x["segment_id"]: x for x in valid}
    rows_by_arm = {}
    for arm, rows in data.items():
        assert len(rows) == 200
        assert [r["segment_id"] for r in rows] == ids, arm
        assert all(r["source"] == reference[r["segment_id"]]["source"] for r in rows)
        assert all(r["reference"] == reference[r["segment_id"]]["target"] for r in rows)
        assert all(isinstance(r[arm + "_COMET"], (int, float)) for r in rows)
        assert all(isinstance(r["deepseek_COMET"], (int, float)) for r in rows)
        rows_by_arm[arm] = rows
    baseline = rows_by_arm["D"]
    assert all(
        rows_by_arm[arm][i]["deepseek_COMET"] == baseline[i]["deepseek_COMET"]
        for arm in data for i in range(200)
    )

    module = {}
    for arm, rows in rows_by_arm.items():
        by_module = defaultdict(list)
        for r in rows:
            by_module[r["module"]].append(r[arm + "_COMET"] - r["deepseek_COMET"])
        module[arm] = {key: summary(values) for key, values in sorted(by_module.items())}

    lengths = {}
    for arm, rows in rows_by_arm.items():
        bins = defaultdict(list)
        for r in rows:
            n = r["source_words"]
            bin_name = "01-10" if n <= 10 else "11-25" if n <= 25 else "26+"
            bins[bin_name].append(r[arm + "_COMET"] - r["deepseek_COMET"])
        lengths[arm] = {key: summary(values) for key, values in sorted(bins.items())}

    training = load_jsonl(TRAIN)
    assert len(training) == 6463
    counts = Counter(r["module"] for r in training)
    valid_counts = Counter(r["module"] for r in valid)
    audited_terms = ["Caer Suvio", "Molag Bal", "Razor King", "Falen Mar", "Bal Fell", "Tel Branora"]
    term_exact_counts = {}
    for term in audited_terms:
        matches = [r for r in training if term.casefold() in r["source"].casefold()]
        term_exact_counts[term] = {
            "source_occurrences": len(matches),
            "matching_training_ids": [r["segment_id"] for r in matches],
        }
    worst = sorted(
        baseline, key=lambda r: r["D_COMET"] - r["deepseek_COMET"]
    )[:12]
    result = {
        "status": "EXPLORATORY_DEV_DIAGNOSTIC_NOT_TEST_OR_HUMAN_QUALITY_JUDGMENT",
        "utc": datetime.now(timezone.utc).isoformat(),
        "rows": 200,
        "sources": {str(path.relative_to(ROOT)): sha(path) for path in [*SOURCES.values(), TRAIN, VALID]},
        "overall": {
            arm: summary([r[arm + "_COMET"] - r["deepseek_COMET"] for r in rows])
            for arm, rows in rows_by_arm.items()
        },
        "module": module,
        "length_bins": lengths,
        "training_module_counts": dict(sorted(counts.items())),
        "validation_module_counts": dict(sorted(valid_counts.items())),
        "term_exact_counts": term_exact_counts,
        "worst_D_ids": [
            {
                "segment_id": r["segment_id"],
                "key": r["key"],
                "module": r["module"],
                "source_words": r["source_words"],
                "D_minus_DeepSeek_COMET": r["D_COMET"] - r["deepseek_COMET"],
            }
            for r in worst
        ],
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "summary.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"output": str(OUT / "summary.json"), "rows": 200, "source_hashes": len(result["sources"])}, ensure_ascii=False))


if __name__ == "__main__":
    main()
