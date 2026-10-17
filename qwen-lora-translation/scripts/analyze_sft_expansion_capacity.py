#!/usr/bin/env python3
"""Read-only capacity and concentration audit for the frozen EK2 reserve."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import unicodedata


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data/prepared/ek2-real-v0.1"
V1 = ROOT / "data/prepared/ek2-expanded-sft-v1"
V2 = ROOT / "data/prepared/ek2-expanded-sft-v2-lore-ui"
QE = ROOT / "reports/reserve-qe-20260922"
OUT = ROOT / "reports/sft-expansion-capacity-20260923"


def rows(path):
    return [json.loads(line) for line in path.open()]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_norm(value):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", value)).strip().casefold()


def main():
    source_files = {
        "original_summary": BASE / "summary.json",
        "original_annotations": BASE / "annotations.jsonl",
        "original_sft_train": BASE / "canonical/train_sft.jsonl",
        "v1_summary": V1 / "summary.json",
        "v1_decisions": V1 / "selection_decisions.jsonl",
        "v2_summary": V2 / "summary.json",
        "v2_decisions": V2 / "selection_decisions.jsonl",
        "v2_train": V2 / "canonical/train_sft.jsonl",
        "qe_result": QE / "result.json",
        "epoch_comparison": ROOT / "reports/sft-epochs-2026-09-22/summary.json",
    }
    original = json.loads(source_files["original_summary"].read_text())
    v1 = json.loads(source_files["v1_summary"].read_text())
    v2 = json.loads(source_files["v2_summary"].read_text())
    decisions = rows(source_files["v2_decisions"])
    train = rows(source_files["v2_train"])
    annotations = {row["segment_id"]: row for row in rows(source_files["original_annotations"])}
    epochs = json.loads(source_files["epoch_comparison"].read_text())["epochs"]
    if len(decisions) != original["reserve_pairs"] or len(train) != v2["train_total"]:
        raise ValueError("Frozen reserve or v2 training count changed")
    selected = [d for d in decisions if d["v2_selected"]]
    clean_capped = [
        d for d in decisions if not d["v2_selected"] and d["v1_reasons"] == ["group_cap_100"]
    ]
    qe_tail = [d for d in decisions if "qe_suspected_error_tail" in d["v1_reasons"]]
    other_held = [
        d for d in decisions if not d["v2_selected"]
        and d not in clean_capped and d not in qe_tail
    ]
    if len(selected) != 5922 or len(clean_capped) != 1011 or len(qe_tail) != 2314 or len(other_held) != 8:
        raise ValueError("Reserve decision strata changed")

    train_ids = {row["segment_id"] for row in train}
    original_train_ids = {row["segment_id"] for row in rows(source_files["original_sft_train"])}
    if train_ids != original_train_ids | {d["segment_id"] for d in selected}:
        raise ValueError("V2 training identities differ from original SFT plus selected reserve")
    train_groups = Counter(row["leakage_group_id"] for row in train)
    capped_groups = Counter(d["group_id"] for d in clean_capped)
    if any(d["segment_id"] in train_ids for d in clean_capped):
        raise ValueError("Already trained row in remaining reserve")
    if any(d["group_id"] not in train_groups for d in clean_capped):
        raise ValueError("Clean cap remainder unexpectedly adds a new group")

    holdouts = [
        row for split in ("valid", "test", "challenge", "train_grpo")
        for row in rows(BASE / "canonical" / f"{split}.jsonl")
    ]
    forbidden_ids = {row["segment_id"] for row in holdouts}
    forbidden_groups = {row["leakage_group_id"] for row in holdouts}
    future = [annotations[d["segment_id"]] for d in clean_capped]
    if ({row["segment_id"] for row in future} & forbidden_ids
            or {row["leakage_group_id"] for row in future} & forbidden_groups):
        raise ValueError("Clean reserve crosses a frozen holdout or GRPO group")
    if {source_norm(row["source"]) for row in future} & {
        source_norm(row["source"]) for row in holdouts
    }:
        raise ValueError("Clean reserve reuses a frozen holdout or GRPO source")

    possible_with_quality_screen = len(train) + len(clean_capped)
    all_eligible_with_frozen_holdouts = original["splits"]["train_sft"]["rows"] + original["reserve_pairs"]
    if possible_with_quality_screen != 7939 or all_eligible_with_frozen_holdouts != 10261:
        raise ValueError("Capacity arithmetic changed")

    cap_scenarios = {}
    for cap in (150, 200, 300, 400, 500, 800):
        extra = sum(min(amount, max(0, cap - train_groups[group])) for group, amount in capped_groups.items())
        cap_scenarios[str(cap)] = {
            "additional_rows_after_retaining_v2": extra,
            "total_rows_after_retaining_v2": len(train) + extra,
            "new_independent_groups": 0,
        }

    group_counts = capped_groups.most_common()
    result = {
        "scope": "Frozen local aligned EK2 corpus; no new files or human review",
        "source_files": {key: {"path": str(path.relative_to(ROOT)), "sha256": sha(path)}
                         for key, path in source_files.items()},
        "arithmetic": {
            "aligned_pairs": original["input_pairs"],
            "initially_eligible_pairs": original["eligible_pairs"],
            "initial_held_quality_review": original["hold_pairs"],
            "frozen_validation_test_challenge": sum(original["splits"][x]["rows"] for x in ("valid", "test", "challenge")),
            "frozen_grpo_train": original["splits"]["train_grpo"]["rows"],
            "original_sft_train": original["splits"]["train_sft"]["rows"],
            "qe_scored_reserve": original["reserve_pairs"],
            "v1_total": v1["train_total"],
            "v2_total": v2["train_total"],
            "v2_reserve_selected": len(selected),
            "same_screen_clean_capped_remainder": len(clean_capped),
            "clean_capped_remainder_supervised_tokens": sum(row["tokens"]["supervised"] for row in future),
            "v2_supervised_tokens": sum(row["tokens"]["supervised"] for row in train),
            "one_epoch_step_increase_fraction": len(clean_capped) / len(train),
            "same_screen_no_group_cap_ceiling": possible_with_quality_screen,
            "qe_suspected_error_tail_not_currently_trainable": len(qe_tail),
            "other_repeated_or_spotcheck_hold": len(other_held),
            "initially_eligible_ceiling_if_all_reserve_accepted": all_eligible_with_frozen_holdouts,
            "ceiling_if_grpo_train_repurposed": all_eligible_with_frozen_holdouts + original["splits"]["train_grpo"]["rows"],
        },
        "clean_capped_remainder": {
            "rows": len(clean_capped),
            "groups": len(capped_groups),
            "novel_groups_vs_v2": len(set(capped_groups) - set(train_groups)),
            "top_four_group_rows": sum(amount for _, amount in group_counts[:4]),
            "top_four_share": sum(amount for _, amount in group_counts[:4]) / len(clean_capped),
            "text_types": dict(Counter(annotations[d["segment_id"]]["annotation"]["text_type"] for d in clean_capped)),
            "max_group_size_if_all_added": max(train_groups[g] + n for g, n in capped_groups.items()),
            "no_frozen_holdout_or_grpo_id_or_group_overlap": True,
            "no_frozen_holdout_or_grpo_exact_source_overlap": True,
        },
        "qe_tail": {
            "rows": len(qe_tail),
            "groups": len({d["group_id"] for d in qe_tail}),
            "novel_groups_vs_v2": len({d["group_id"] for d in qe_tail} - set(train_groups)),
            "interpretation": "MetricX-QE high-score suspected-error pool, not independently adjudicated bad translations",
        },
        "retain_v2_incremental_group_cap_scenarios": cap_scenarios,
        "overfitting_observation_1006_row_four_epoch": [
            {key: row[key] for key in ("epoch", "training_token_weighted_loss", "valid_loss", "COMET", "BLEU")}
            for row in epochs
        ],
        "limits": [
            "QE screen is triage, not human translation-quality certification.",
            "Adding more rows to existing large groups may add little independent scene diversity.",
            "The 10,261 ceiling admits QE-suspected errors and is not a recommendation to train on all rows.",
            "Repurposing GRPO rows breaks the independent SFT-versus-GRPO training-data comparison.",
            "Four-epoch overfitting was observed on a smaller 1,006-row run with different settings; it does not prove the same threshold for larger runs.",
        ],
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "capacity.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"output": str((OUT / "capacity.json").relative_to(ROOT)),
                      "arithmetic": result["arithmetic"],
                      "remainder": {key: result["clean_capped_remainder"][key]
                                    for key in ("rows", "groups", "novel_groups_vs_v2", "top_four_share")}},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
