#!/usr/bin/env python3
"""Audit split isolation, exact formatting, term coverage and file provenance for the synthetic pilot."""

import argparse
import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from difflib import SequenceMatcher
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def closing_brace(text, start):
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return i
    raise ValueError("unclosed brace")


def brace_signature(text):
    """Recognize the named variables and unquoted ICU plural subset used by this dataset."""
    signatures, i = Counter(), 0
    while i < len(text):
        if text[i] == "}":
            raise ValueError("unexpected closing brace")
        if text[i] != "{":
            i += 1
            continue
        end = closing_brace(text, i)
        content = text[i + 1:end]
        fields = [p.strip() for p in content.split(",", 2)]
        if len(fields) == 1:
            if not re.fullmatch(r"[A-Za-z_]\w*", fields[0]):
                raise ValueError(f"unsupported variable: {content}")
            signatures[("variable", fields[0])] += 1
        elif len(fields) == 3 and fields[1] in {"plural", "select", "selectordinal"}:
            variable, kind, rest = fields
            branch_info, j = [], 0
            while j < len(rest):
                if rest[j].isspace():
                    j += 1
                    continue
                match = re.match(r"(=?-?\d+|[A-Za-z_]\w*)\s*\{", rest[j:])
                if not match:
                    raise ValueError("unsupported ICU branch syntax")
                key = match.group(1)
                start = j + match.end() - 1
                stop = closing_brace(rest, start)
                body = rest[start + 1:stop]
                nested = tuple(sorted(brace_signature(body).items()))
                branch_info.append((key, body.count("#"), nested))
                j = stop + 1
            keys = [branch[0] for branch in branch_info]
            if "other" not in keys or len(keys) != len(set(keys)):
                raise ValueError("ICU requires distinct branches including other")
            signatures[("icu", variable, kind, tuple(sorted(branch_info)))] += 1
        else:
            raise ValueError("unsupported brace construct")
        i = end + 1
    return signatures


def format_signature(text):
    tags = re.findall(r"</?[A-Za-z][^>]*>", text)
    stack = []
    for tag in tags:
        name = re.match(r"</?([A-Za-z]\w*)", tag).group(1)
        if tag.startswith("</"):
            if not stack or stack.pop() != name:
                raise ValueError("unbalanced rich-text tags")
        elif not tag.endswith("/>"):
            stack.append(name)
    if stack:
        raise ValueError("unclosed rich-text tag")
    return {
        "brace": brace_signature(text),
        "printf": Counter(re.findall(r"%(?:\d+\$)?[-+0 #]*\d*(?:\.\d+)?[sdif]", text)),
        "tags": tags,
        "line_breaks": text.count("\n"),
        "digit_tokens": Counter(re.findall(r"\d+(?:\.\d+)?%?", text)),
    }


def normalized(text, mask_values=False):
    text = unicodedata.normalize("NFKC", text).casefold()
    if mask_values:
        text = re.sub(r"<[^>]*>", " ", text)
        text = re.sub(r"\{[A-Za-z_]\w*\}", " VARIABLE ", text)
        text = re.sub(r"\d+(?:\.\d+)?", " NUMBER ", text)
    return " ".join(re.findall(r"\w+", text))


def audit(pack):
    manifest = json.loads((pack / "manifest.json").read_text())
    glossary = json.loads((pack.parent / "glossary.json").read_text())
    annotations = {r["segment_id"]: r for r in read_jsonl(pack / "annotations.jsonl")}
    splits = {name: read_jsonl(pack / "canonical" / f"{name}.jsonl") for name in ("train", "valid", "test", "control")}
    indexed = [(split, row) for split, rows in splits.items() for row in rows]
    errors, group_splits, ids, source_ids, normalized_ids, target_ids = [], defaultdict(set), [], defaultdict(list), defaultdict(list), defaultdict(list)
    format_counts = Counter()
    term_coverage = {split: Counter() for split in splits}
    for split, row in indexed:
        sid = row["segment_id"]
        ids.append(sid)
        group_splits[row["leakage_group_id"]].add(split)
        source_ids[normalized(row["source"])].append(sid)
        normalized_ids[normalized(row["source"], True)].append(sid)
        target_ids[normalized(row["target"])].append(sid)
        for field in ("source", "target", "context", "module", "leakage_group_id"):
            if not isinstance(row.get(field), str) or not row[field].strip():
                errors.append(f"{sid}: missing {field}")
        if not row["synthetic"] or row["provenance"]["independent_human_review"]:
            errors.append(f"{sid}: incorrect synthetic/human provenance")
        if re.search(r"[\u4e00-\u9fff]", row["source"] + row["context"]):
            errors.append(f"{sid}: Chinese text in source-side input")
        if not re.search(r"[\u4e00-\u9fff]", row["target"]):
            errors.append(f"{sid}: no Chinese in target")
        try:
            source_format, target_format = format_signature(row["source"]), format_signature(row["target"])
            for key in source_format:
                if source_format[key] != target_format[key]:
                    errors.append(f"{sid}: {key} mismatch")
            if source_format["brace"]:
                format_counts["rows_with_braces"] += 1
            if any(k[0] == "icu" for k in source_format["brace"]):
                format_counts["rows_with_icu"] += 1
            for key in ("printf", "tags", "line_breaks", "digit_tokens"):
                if source_format[key]:
                    format_counts["rows_with_" + key] += 1
        except ValueError as exc:
            errors.append(f"{sid}: {exc}")
        annotation = annotations.get(sid)
        if not annotation or annotation["split"] != split:
            errors.append(f"{sid}: annotation missing or wrong split")
            continue
        for term in annotation["expected_terms"]:
            term_coverage[split][term["term_id"]] += term["occurrences"]
            if sum(row["target"].count(t) for t in term["accepted_targets"]) < term["occurrences"]:
                errors.append(f"{sid}: reference term missing: {term['term_id']}")
        if split == "control":
            for term in glossary["terms"]:
                if any(t in row["target"] for t in term["targets"]):
                    errors.append(f"{sid}: project term leaked into control reference")
    duplicated_ids = [sid for sid, count in Counter(ids).items() if count > 1]
    source_duplicates = [v for v in source_ids.values() if len(v) > 1]
    normalized_duplicates = [v for v in normalized_ids.values() if len(v) > 1]
    target_duplicates = [v for v in target_ids.values() if len(v) > 1]
    overlapping_groups = {k: sorted(v) for k, v in group_splits.items() if len(v) > 1}
    if duplicated_ids or source_duplicates or normalized_duplicates or overlapping_groups:
        errors.append("duplicate IDs/sources/value-masked sources or overlapping authored groups")
    cross_split_pairs = []
    normalized_rows = [(split, row, normalized(row["source"], True).split()) for split, row in indexed]
    for (split_a, a, words_a), (split_b, b, words_b) in combinations(normalized_rows, 2):
        if split_a == split_b:
            continue
        ratio = SequenceMatcher(None, words_a, words_b, autojunk=False).ratio()
        cross_split_pairs.append({"left": a["segment_id"], "right": b["segment_id"], "left_split": split_a, "right_split": split_b, "word_sequence_ratio": round(ratio, 6)})
    cross_split_pairs.sort(key=lambda p: p["word_sequence_ratio"], reverse=True)
    candidates = [p for p in cross_split_pairs if p["word_sequence_ratio"] >= 0.8]
    if set(annotations) != set(ids):
        errors.append("annotation IDs do not exactly match dataset IDs")
    for split in ("test", "control"):
        inputs = read_jsonl(pack / "eval_inputs" / f"{split}.jsonl")
        gold = read_jsonl(pack / "eval_gold" / f"{split}.jsonl")
        expected_ids = [r["segment_id"] for r in splits[split]]
        if [r["segment_id"] for r in inputs] != expected_ids or [r["segment_id"] for r in gold] != expected_ids:
            errors.append(f"{split}: input/reference ID mismatch")
        if any(set(r) & {"target", "reference", "expected_terms", "difficulty"} for r in inputs):
            errors.append(f"{split}: evaluation answer/label leakage")
    if (pack / "mlx/test.jsonl").exists() or (pack / "mlx/control.jsonl").exists():
        errors.append("held-out rows exposed in MLX training directory")
    for group_name, base in (("source_files", ROOT), ("files", pack)):
        for item in manifest[group_name]:
            path = base / item["path"]
            if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != item["sha256"]:
                errors.append(f"hash mismatch: {item['path']}")
    unseen_test_terms = set(term_coverage["test"]) - set(term_coverage["train"])
    if unseen_test_terms:
        errors.append("test requires project terms absent from training")
    return {
        "checked_utc": datetime.now(timezone.utc).isoformat(),
        "status": "PASS_STRUCTURAL_CHECKS" if not errors else "FAIL",
        "dataset_id": manifest["dataset_id"],
        "record_counts": {s: len(r) for s, r in splits.items()},
        "group_counts": {s: len({r['leakage_group_id'] for r in rows}) for s, rows in splits.items()},
        "test_strata": dict(Counter(annotations[r["segment_id"]]["difficulty"] for r in splits["test"])),
        "format_coverage": dict(format_counts),
        "term_occurrence_coverage": {s: dict(c) for s, c in term_coverage.items()},
        "duplicate_ids": duplicated_ids, "normalized_source_duplicates": source_duplicates,
        "value_masked_source_duplicates": normalized_duplicates, "exact_normalized_target_duplicates": target_duplicates,
        "overlapping_groups": overlapping_groups,
        "near_duplicate_threshold": 0.8, "near_duplicate_candidates": candidates,
        "closest_cross_split_pairs": cross_split_pairs[:12],
        "errors": errors,
        "limits": [
            "References were authored by the same assistant as the sources, with no independent human review; structural PASS is not linguistic certification.",
            "Group IDs and lexical similarity checks cannot prove the absence of all semantic overlap; independently inspect the highest-similarity pairs.",
            "The format parser supports the named-variable, printf, rich-text and unquoted ICU subset present here, not every game formatting language.",
            "Digit-token equality does not verify every written-out number or the logical meaning of a sentence.",
            "Challenge difficulty is uncalibrated; no baseline has been run and no example was selected because a baseline failed it.",
            "240 training examples can support a pilot but cannot guarantee measurable gains on an already strong 27B model.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", type=Path, default=ROOT / "data/synthetic/v0.1/pack")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = audit(args.pack.resolve())
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as stream:
            stream.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({k: result[k] for k in ("status", "record_counts", "group_counts", "test_strata", "format_coverage", "near_duplicate_candidates", "errors")}, ensure_ascii=False, indent=2))
    if result["errors"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
