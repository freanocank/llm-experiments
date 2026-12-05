"""Screen existing bilingual corpus for possible new terminology evaluation rows."""

from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import runpy


RUN = Path(__file__).resolve().parents[1]
PROJECT = RUN.parents[1]
PREPARED = PROJECT / "data/prepared"
CORPUS = PREPARED / "ek2-real-v0.1"
CLAIM = re.compile(r"\bclaims?\b", re.IGNORECASE)


def fingerprint(path, data):
    return {
        "path": path.relative_to(PROJECT.parent).as_posix(),
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    }


def read_rows(path):
    data = path.read_bytes()
    if path.suffix == ".json":
        rows = json.loads(data)
    else:
        rows = [json.loads(line) for line in data.splitlines() if line.strip()]
    return rows, {**fingerprint(path, data), "rows": len(rows)}


def source_key(row):
    return row.get("source_file"), row.get("key")


def overlapping_groups(paths, corpus, normalize):
    ids, keys, texts = set(), set(), set()
    files = []
    for path in paths:
        rows, record = read_rows(path)
        files.append(record)
        ids.update(row["segment_id"] for row in rows if row.get("segment_id"))
        keys.update(source_key(row) for row in rows if all(source_key(row)))
        texts.update(normalize(row["source"]) for row in rows if row.get("source"))
    groups = {
        row["leakage_group_id"]
        for row in corpus
        if row["segment_id"] in ids or source_key(row) in keys or normalize(row["source"]) in texts
    }
    return groups, files


def main():
    rules_path = CORPUS / "frozen_code/corpus_rules.py"
    rules = runpy.run_path(str(rules_path))
    corpus, corpus_record = read_rows(CORPUS / "annotations.jsonl")
    before_matching = sorted(PREPARED.glob("**/canonical/*.jsonl"))
    train = [p for p in before_matching if p.name in {"train_sft.jsonl", "train_grpo.jsonl"}]
    evaluation = [p for p in before_matching if p.name in {"valid.jsonl", "test.jsonl", "challenge.jsonl"}]
    evaluation += [
        PROJECT / "runs/2026-10-12_challenge100_01/inputs/scoring_rows.jsonl",
        PROJECT / "runs/2026-10-14_seed44_semantic_generation_01/inputs/dev200.prompts.json",
        PROJECT / "runs/2026-10-14_seed44_semantic_generation_01/inputs/regression300.prompts.json",
    ]
    train_groups, train_files = overlapping_groups(train, corpus, rules["normalized"])
    eval_groups, eval_files = overlapping_groups(evaluation, corpus, rules["normalized"])

    visible_hits = [row for row in corpus if CLAIM.search(rules["visible"](row["source"]))]
    survivors = [row for row in visible_hits if row["leakage_group_id"] not in train_groups | eval_groups]
    candidates = [row for row in survivors if row["selection_status"] == "eligible_auto_screened"]
    candidate_ids = {row["segment_id"] for row in candidates}
    shortlist = [
        {
            "segment_id": row["segment_id"],
            "leakage_group_id": row["leakage_group_id"],
            "module": row["module"],
            "source": row["source"],
            "project_reference": row["target"],
            "corpus_split": row["split"],
            "corpus_screen_reasons": row["selection_reasons"],
            "review_status": "pending_term_review" if row["segment_id"] in candidate_ids else "excluded_by_corpus_screen",
        }
        for row in survivors
    ]
    local_path = RUN / "inputs/claim-review.local.jsonl"
    local_data = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in shortlist).encode("utf-8")
    local_path.write_bytes(local_data)

    v3_path = PREPARED / "ek2-sft-v3-curated-pilot-20260923/canonical/train_sft.jsonl"
    v3, v3_record = read_rows(v3_path)
    summary = {
        "audit_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "Metadata and visible-text screening; no model execution or new human ratings",
        "term_regex": CLAIM.pattern,
        "training_snapshot": {
            "file": v3_record,
            "literal_hits": sum(bool(CLAIM.search(row["source"])) for row in v3),
            "independent_human_reviewed_rows": sum(row["independent_human_review"] is True for row in v3),
        },
        "search_corpus": corpus_record,
        "corpus_rules": fingerprint(rules_path, rules_path.read_bytes()),
        "corpus_literal_hits": sum(bool(CLAIM.search(row["source"])) for row in corpus),
        "corpus_visible_hits": len(visible_hits),
        "independent_human_reviewed_visible_hits": sum(row["independent_human_review"] is True for row in visible_hits),
        "overlap_method": "Match segment ID, source file and key together, or whitespace-normalized case-folded source. Expand matches to the search corpus's existing leakage groups.",
        "training_files": train_files,
        "evaluation_files": eval_files,
        "visible_hits_in_training_groups": sum(row["leakage_group_id"] in train_groups for row in visible_hits),
        "visible_hits_in_evaluation_groups": sum(row["leakage_group_id"] in eval_groups for row in visible_hits),
        "visible_hits_in_both": sum(row["leakage_group_id"] in train_groups & eval_groups for row in visible_hits),
        "visible_hits_outside_screened_groups": len(survivors),
        "survivor_groups": len({row["leakage_group_id"] for row in survivors}),
        "survivors_by_module": dict(Counter(row["module"] for row in survivors)),
        "survivors_by_corpus_screen_status": dict(Counter(row["selection_status"] for row in survivors)),
        "excluded_reasons": dict(Counter(reason for row in survivors if row["segment_id"] not in candidate_ids for reason in row["selection_reasons"])),
        "term_review_queue_rows": len(candidates),
        "term_review_queue_reviewed_rows": sum(row["independent_human_review"] is True for row in candidates),
        "local_shortlist": fingerprint(local_path, local_data),
        "limits": [
            "Split membership and group overlap are conservative screening criteria for the listed local files.",
            "Earlier outputs and model pretraining are outside the audit scope.",
            "The lexical match does not establish the land-right sense or validate the project reference.",
        ],
    }
    (RUN / "outputs/corpus-audit.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Screened {len(corpus)} annotated rows, {len(train_files)} training files and {len(eval_files)} evaluation files.")
    print(f"Visible matches: {len(visible_hits)}; outside screened groups: {len(survivors)}; queued for review: {len(candidates)}.")
    print("Saved outputs/corpus-audit.json and local inputs/claim-review.local.jsonl. No models loaded.")


if __name__ == "__main__":
    main()
