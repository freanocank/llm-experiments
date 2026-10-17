#!/usr/bin/env python3
"""Read-only audit of EK2 training/holdout overlap at several text grains."""

from collections import defaultdict
from difflib import SequenceMatcher
import hashlib
import json
from pathlib import Path
import re
import unicodedata

from corpus_rules import family_text, near_duplicate_edges


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data/prepared/ek2-real-v0.1/canonical"
V1 = ROOT / "data/prepared/ek2-expanded-sft-v1/canonical"
V2 = ROOT / "data/prepared/ek2-expanded-sft-v2-lore-ui/canonical"
PATHS = {
    "sft_original": BASE / "train_sft.jsonl",
    "grpo_original": BASE / "train_grpo.jsonl",
    "validation": BASE / "valid.jsonl",
    "test": BASE / "test.jsonl",
    "challenge": BASE / "challenge.jsonl",
    "sft_expanded_v1": V1 / "train_sft.jsonl",
    "sft_expanded_v2": V2 / "train_sft.jsonl",
}
HOLDOUTS = ("validation", "test", "challenge")
OUT = ROOT / "reports/data-overlap-audit-20260923"


def read_jsonl(path):
    return [json.loads(line) for line in path.open()]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_norm(value):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", value)).strip().casefold()


def target_norm(value):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", value)).casefold()


def values(rows, field):
    if field == "source_norm":
        return {source_norm(row["source"]) for row in rows}
    if field == "target_norm":
        return {target_norm(row["target"]) for row in rows}
    if field == "pair_norm":
        return {(source_norm(row["source"]), target_norm(row["target"])) for row in rows}
    if field == "source_family":
        return {family_text(row["source"]) for row in rows}
    return {row[field] for row in rows}


def compare(left, right):
    return {
        field: len(values(left, field) & values(right, field))
        for field in (
            "segment_id", "leakage_group_id", "source_norm", "target_norm",
            "pair_norm", "source_family",
        )
    }


def exported_messages_check(package, split, canonical):
    name = "train" if split == "train_sft" else "valid"
    path = package / "training/sft" / f"{name}.jsonl"
    exported = read_jsonl(path)
    mismatches = []
    for index, (row, item) in enumerate(zip(canonical, exported)):
        messages = item.get("messages", [])
        if len(messages) != 3 or [m.get("role") for m in messages] != ["system", "user", "assistant"]:
            mismatches.append(index)
            continue
        user = messages[1]["content"]
        source = user.split("\nSource text:\n", 1)[1] if "\nSource text:\n" in user else None
        if source != row["source"] or messages[2]["content"] != row["target"]:
            mismatches.append(index)
    return {
        "path": str(path.relative_to(ROOT)), "sha256": sha(path),
        "canonical_rows": len(canonical), "exported_rows": len(exported),
        "mismatch_row_indices": mismatches,
    }


def short_text(value):
    # Match short strings after masking dynamic markup, with deterministic blocking.
    return family_text(value)


def short_candidates(train, holdouts):
    indexed = [(short_text(row["source"]), row) for row in train]
    postings = defaultdict(list)
    for index, (text, _) in enumerate(indexed):
        if len(text.split()) <= 9:
            for token in set(text.split()):
                if len(token) >= 4 and token != "dynamic":
                    postings[token].append(index)
    findings = {}
    for split, rows in holdouts.items():
        pairs = []
        for row in rows:
            text = short_text(row["source"])
            tokens = text.split()
            if len(tokens) > 8:
                continue
            candidates = {
                index for token in set(tokens) if len(token) >= 4 and token != "dynamic"
                for index in postings.get(token, ())
            }
            for index in candidates:
                other_text, other = indexed[index]
                if abs(len(text) - len(other_text)) > max(
                    10, int(.35 * max(len(text), len(other_text)))
                ):
                    continue
                similarity = SequenceMatcher(None, text, other_text).ratio()
                if similarity >= .8:
                    pairs.append({
                        "holdout_id": row["segment_id"],
                        "train_id": other["segment_id"],
                        "similarity": round(similarity, 6),
                        "holdout_source": row["source"],
                        "train_source": other["source"],
                    })
        findings[split] = sorted(
            pairs, key=lambda item: (
                -item["similarity"], item["holdout_id"], item["train_id"]
            )
        )
    return findings


def main():
    rows = {name: read_jsonl(path) for name, path in PATHS.items()}
    result = {
        "scope": "local canonical EK2 data only; not Qwen pretraining or external corpora",
        "source_files": {
            name: {"path": str(path.relative_to(ROOT)), "rows": len(rows[name]), "sha256": sha(path)}
            for name, path in PATHS.items()
        },
        "checks": {},
        "within_train_duplicates": {},
        "version_containment": {},
        "exported_training_messages": {},
    }
    for label, package, split in (
        ("sft_original", BASE.parent, "train_sft"),
        ("sft_expanded_v1", V1.parent, "train_sft"),
        ("sft_expanded_v2", V2.parent, "train_sft"),
        ("validation_original", BASE.parent, "valid"),
        ("validation_expanded_v2", V2.parent, "valid"),
    ):
        canonical = rows["validation" if split == "valid" else label]
        result["exported_training_messages"][label] = exported_messages_check(
            package, split, canonical
        )
    for train_name in ("sft_original", "grpo_original", "sft_expanded_v1", "sft_expanded_v2"):
        result["checks"][train_name] = {
            holdout: compare(rows[train_name], rows[holdout]) for holdout in HOLDOUTS
        }
        if train_name != "grpo_original":
            result["checks"][train_name]["grpo_original"] = compare(
                rows[train_name], rows["grpo_original"]
            )
        result["within_train_duplicates"][train_name] = {
            field: len(rows[train_name]) - len(values(rows[train_name], field))
            for field in ("segment_id", "source_norm", "pair_norm")
        }
    result["checks"]["holdout_pairs"] = {
        f"{a}_vs_{b}": compare(rows[a], rows[b])
        for a, b in (("validation", "test"), ("validation", "challenge"), ("test", "challenge"))
    }
    for earlier, later in (("sft_original", "sft_expanded_v1"), ("sft_expanded_v1", "sft_expanded_v2")):
        old = {row["segment_id"]: row for row in rows[earlier]}
        new = {row["segment_id"]: row for row in rows[later]}
        result["version_containment"][f"{earlier}_in_{later}"] = {
            "old_rows": len(old), "shared_ids": len(old.keys() & new.keys()),
            "identical_rows": sum(old[key] == new.get(key) for key in old),
        }

    all_names = ("sft_expanded_v2", "grpo_original", *HOLDOUTS)
    combined = [(name, row) for name in all_names for row in rows[name]]
    family = [family_text(row["source"]) for _, row in combined]
    near = {}
    for threshold in (.75, .6, .5):
        pairs = []
        for i, j, similarity in near_duplicate_edges(family, threshold=threshold):
            if combined[i][0] == combined[j][0]:
                continue
            left_name, left = combined[i]
            right_name, right = combined[j]
            pairs.append({
                "left_split": left_name, "right_split": right_name,
                "left_id": left["segment_id"], "right_id": right["segment_id"],
                "trigram_jaccard": similarity,
                "left_source": left["source"], "right_source": right["source"],
            })
        near[str(threshold)] = sorted(
            pairs, key=lambda item: (-item["trigram_jaccard"], item["left_id"], item["right_id"])
        )
    result["source_trigram_near_pairs_cross_split"] = near
    result["short_source_candidates"] = short_candidates(
        rows["sft_expanded_v2"], {key: rows[key] for key in HOLDOUTS}
    )
    train_targets = defaultdict(list)
    for row in rows["sft_expanded_v2"]:
        train_targets[target_norm(row["target"])].append(row)
    result["same_target_different_source"] = {}
    for split in HOLDOUTS:
        matches = []
        for row in rows[split]:
            for other in train_targets.get(target_norm(row["target"]), ()):
                matches.append({
                    "holdout_id": row["segment_id"], "train_id": other["segment_id"],
                    "holdout_source": row["source"], "train_source": other["source"],
                    "shared_target": row["target"],
                })
        result["same_target_different_source"][split] = matches

    run = ROOT / "runs/2026-09-23_sft_expanded_depth32_lore_ui_01"
    config = json.loads((run / "inputs/config.json").read_text())
    order = json.loads((run / "inputs/training_order.json").read_text())["ids"]
    result["active_run_input_check"] = {
        "run_path": str(run.relative_to(ROOT)),
        "configured_dataset": config["dataset"],
        "configured_train_count": config["train_count"],
        "training_order_count": len(order),
        "training_order_unique_ids": len(set(order)),
        "order_ids_match_v2_canonical": set(order) == values(rows["sft_expanded_v2"], "segment_id"),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({
        "report": str((OUT / "results.json").relative_to(ROOT)),
        "counts": {name: len(records) for name, records in rows.items()},
        "v2_vs_validation": result["checks"]["sft_expanded_v2"]["validation"],
        "v2_vs_test": result["checks"]["sft_expanded_v2"]["test"],
        "v2_vs_challenge": result["checks"]["sft_expanded_v2"]["challenge"],
        "fuzzy_075_cross": len(near["0.75"]),
        "fuzzy_06_cross": len(near["0.6"]),
        "fuzzy_05_cross": len(near["0.5"]),
        "short_valid_candidates": len(result["short_source_candidates"]["validation"]),
        "same_target_valid": len(result["same_target_different_source"]["validation"]),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
