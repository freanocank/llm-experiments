#!/usr/bin/env python3
"""Append real QE-passed lore/UI rows excluded only by the v1 group cap."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil

from corpus_rules import normalized
from prepare_real_corpus import profile, prompt_messages
from sft_support import read_jsonl, sha, utc, write_json


ROOT = Path(__file__).resolve().parents[1]
V1 = ROOT / "data/prepared/ek2-expanded-sft-v1"
ORIGINAL = ROOT / "data/prepared/ek2-real-v0.1"
TYPES = {"lore_description", "ui_misc"}
CAP = 400
ORDER_SALT = "lore-ui-cap400-42:"


def check_manifest(directory: Path) -> str:
    manifest = directory / "manifest.json"
    for entry in json.loads(manifest.read_text())["files"]:
        if sha(directory / entry["path"]) != entry["sha256"]:
            raise ValueError(f"Frozen input changed: {directory / entry['path']}")
    return sha(manifest)


def write_rows(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")


def stable_key(row: dict) -> str:
    return hashlib.sha256((ORDER_SALT + row["segment_id"]).encode()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        raise ValueError("Use a fresh dataset version")
    v1_manifest = check_manifest(V1)
    original_manifest = check_manifest(ORIGINAL)
    old = read_jsonl(V1 / "canonical/train_sft.jsonl")
    if len(old) != 6463 or len({r["segment_id"] for r in old}) != len(old):
        raise ValueError("Old training package changed")
    old_ids = {r["segment_id"] for r in old}
    counts = Counter(r["leakage_group_id"] for r in old)
    annotations = {r["segment_id"]: r for r in read_jsonl(ORIGINAL / "annotations.jsonl")}
    decisions = read_jsonl(V1 / "selection_decisions.jsonl")
    if len(decisions) != 9255:
        raise ValueError("Reserve decision coverage changed")
    forbidden = set()
    for split in ("train_grpo", "valid", "test", "challenge"):
        forbidden.update(r["leakage_group_id"] for r in read_jsonl(ORIGINAL / f"ids/{split}.jsonl"))
    if set(counts) & forbidden:
        raise ValueError("v1 training group leakage")

    candidates = []
    for d in decisions:
        row = annotations[d["segment_id"]]
        if d["selected"] or d["reasons"] != ["group_cap_100"]:
            continue
        if row["annotation"]["text_type"] not in TYPES:
            continue
        if row["split"] != "reserve" or row["synthetic"] or row["selection_status"] != "eligible_auto_screened":
            raise ValueError("Candidate does not belong to eligible real reserve")
        if row["leakage_group_id"] != d["group_id"] or row["leakage_group_id"] in forbidden:
            raise ValueError("Candidate group identity/leakage changed")
        if row["tokens"]["complete"] > 1024:
            raise ValueError("Candidate exceeds frozen sequence capacity")
        if d["segment_id"] in old_ids:
            raise ValueError("Candidate already in v1")
        candidates.append((d, row))
    candidates.sort(key=lambda pair: stable_key(pair[1]))
    extra = []
    selected_ids = set()
    for d, row in candidates:
        gid = row["leakage_group_id"]
        if counts[gid] >= CAP:
            continue
        selected_ids.add(row["segment_id"])
        counts[gid] += 1
        extra.append({**row, "original_split": "reserve", "split": "train_sft", "group_partition": "train_sft",
                      "expansion_selection": {
                          "MetricX_QE": d["MetricX_QE"],
                          "threshold": json.loads((V1 / "summary.json").read_text())["threshold"],
                          "v1_exclusion": "group_cap_100", "v2_group_cap": CAP,
                      }})
    if len(extra) != 465 or len(extra) != len(selected_ids):
        raise ValueError(f"Unexpected selection count: {len(extra)}")
    combined = old + extra
    if len({r["segment_id"] for r in combined}) != len(combined):
        raise ValueError("Duplicate training identity")
    pairs = [(normalized(r["source"]), normalized(r["target"])) for r in combined]
    if len(pairs) != len(set(pairs)):
        raise ValueError("Duplicate source-target pair")
    if {r["leakage_group_id"] for r in combined} & forbidden:
        raise ValueError("Forbidden group overlap")
    all_groups = {r["segment_id"]: r["leakage_group_id"] for r in annotations.values()}
    for edge in read_jsonl(ORIGINAL / "group_edges.jsonl"):
        if ((edge["a"] in selected_ids and all_groups.get(edge["b"]) in forbidden)
                or (edge["b"] in selected_ids and all_groups.get(edge["a"]) in forbidden)):
            raise ValueError("Selected row crosses frozen leakage edge")

    prompt = json.loads((V1 / "prompt.json").read_text())
    output.mkdir(parents=True)
    write_rows(output / "canonical/train_sft.jsonl", combined)
    write_rows(output / "training/sft/train.jsonl", [
        {"messages": prompt_messages(r, prompt) + [{"role": "assistant", "content": r["target"]}]}
        for r in combined
    ])
    write_rows(output / "ids/train_sft.jsonl", [
        {"segment_id": r["segment_id"], "leakage_group_id": r["leakage_group_id"]}
        for r in combined
    ])
    write_rows(output / "selection_decisions.jsonl", [
        {"segment_id": d["segment_id"], "group_id": d["group_id"],
         "v1_selected": d["selected"], "v1_reasons": d["reasons"],
         "newly_selected": d["segment_id"] in selected_ids,
         "v2_selected": d["selected"] or d["segment_id"] in selected_ids}
        for d in decisions
    ])
    for relative in ("canonical/valid.jsonl", "training/sft/valid.jsonl", "prompt.json"):
        destination = output / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(V1 / relative, destination)
    frozen_code = output / "frozen_code"
    frozen_code.mkdir()
    for script in ("prepare_lore_ui_expansion.py", "prepare_real_corpus.py", "corpus_rules.py", "sft_support.py"):
        shutil.copyfile(ROOT / "scripts" / script, frozen_code / script)
    new_profile = profile(extra)
    summary = {
        "created_utc": utc(), "status": "REAL_QE_PASSED_EXTRA_LORE_UI_PREPARED_NOT_TRAINED",
        "selection": "V1 excluded solely by group_cap_100; lore_description or ui_misc; raise their group cap to 400",
        "v1_train_retained": len(old), "new_rows": len(extra), "train_total": len(combined),
        "new_type_counts": new_profile["text_types"], "new_groups": new_profile["groups"],
        "new_profile": new_profile, "combined_profile": profile(combined),
        "max_group_size": max(counts.values()), "max_complete_tokens": max(r["tokens"]["complete"] for r in combined),
        "forbidden_group_overlap": 0, "valid_prompt_bytes_identical_to_v1": True,
        "source_v1_manifest_sha256": v1_manifest,
        "source_original_manifest_sha256": original_manifest,
        "limitations": [
            "QE triage is not human certification of translation quality",
            "Most newly admitted items share groups with existing train rows; group cap remains 400",
            "A future one-epoch training run has more optimizer steps, so data and compute effects are confounded",
            "Final test/challenge not used for selection",
        ],
    }
    write_json(output / "summary.json", summary)
    (output / "README_ZH.md").write_text(
        "# EK2 真实语料扩充 v2：lore／普通UI\n\n"
        f"准备状态，尚未训练。保留v1全部{len(old)}条，追加{len(extra)}条原项目译文；"
        "新增条目在v1中仅因分组100条上限落选，原MetricX-QE阈值已通过。"
        f"新增类型分布：{new_profile['text_types']}。仅对这两类放宽到每组400条；"
        "冻结valid／prompt与v1逐字节一致，test/challenge不参与。"
        "自动筛选不是人工翻译质量认证，增加数据也会增加训练步数。"
        "详细来源、排除和样本统计见summary.json／selection_decisions.jsonl／manifest.json。\n",
        encoding="utf-8",
    )
    write_json(output / "manifest.json", {"files": [
        {"path": p.relative_to(output).as_posix(), "bytes": p.stat().st_size, "sha256": sha(p)}
        for p in sorted(output.rglob("*")) if p.is_file()
    ]})
    print(json.dumps({"output": str(output), "v1": len(old), "new": len(extra),
                      "total": len(combined), "new_type_counts": new_profile["text_types"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
