#!/usr/bin/env python3
"""Package individually authored synthetic translations into isolated train and evaluation files."""

import argparse
import hashlib
import json
import random
import re
import string
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "data/synthetic/v0.1"
EXPECTED = {"train": 240, "valid": 40, "test": 60, "control": 30}
CHALLENGE_MODULES = {
    "TE07": ("ui", "word_sense"), "TE08": ("combat", "logical_scope"),
    "TE09": ("dialogue", "speaker_intent"), "TE10": ("lore", "project_vs_ordinary_sense"),
    "TE11": ("tutorial", "compositional_transfer"), "TE12": ("ui", "structured_format"),
}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_authored(split):
    rows, group, within_group = [], None, 0
    for line in (DATASET / "authoring" / f"{split}.txt").read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        if line.startswith("@ "):
            group = [part.strip() for part in line[2:].split(" | ", 3)]
            if len(group) != 4:
                raise ValueError(f"Invalid group header: {line}")
            within_group = 0
            continue
        if group is None:
            raise ValueError("A source/target pair appeared before its group header")
        parts = line.split(" ||| ")
        if len(parts) not in (2, 3):
            raise ValueError(f"Expected source, target and optional context: {line}")
        group_id, authored_module, speaker, group_context = group
        module, challenge = CHALLENGE_MODULES.get(group_id, (authored_module, None))
        context = parts[2] if len(parts) == 3 else group_context
        context = re.sub(r"^(?:Routine|Challenge):\s*", "", context)
        within_group += 1
        rows.append({
            "segment_id": f"LR01-{group_id}-{within_group:02d}",
            "project_id": "OUT_OF_PROJECT" if split == "control" else "LANTERN_REACH_SYNTH_V01",
            "source_lang": "en", "target_lang": "zh-Hans",
            "source": parts[0].replace("\\n", "\n"), "target": parts[1].replace("\\n", "\n"),
            "module": module, "context": context,
            "speaker": None if speaker == "none" else speaker,
            "source_file": f"synthetic/v0.1/authoring/{split}.txt",
            "scene_id": group_id, "leakage_group_id": group_id,
            "synthetic": True,
            "provenance": {
                "origin": "Individually authored by the assistant in this task; fictional project; no template expansion or external generation API.",
                "permission_status": "synthetic_experiment", "exported_at": None,
                "reference_author": "same assistant as source author",
                "independent_human_review": False,
            },
        })
    if len(rows) != EXPECTED[split]:
        raise ValueError(f"{split}: expected {EXPECTED[split]} rows, got {len(rows)}")
    return rows


def term_annotations(row, terms):
    if row["project_id"] == "OUT_OF_PROJECT":
        return []
    found = []
    for term in terms:
        pattern = r"\b(?:" + "|".join(re.escape(s) for s in sorted(term["source_forms"], key=len, reverse=True)) + r")\b"
        spans = [list(match.span()) for match in re.finditer(pattern, row["source"])]
        if spans:
            found.append({"term_id": term["term_id"], "source_spans": spans, "occurrences": len(spans), "accepted_targets": term["targets"]})
    return found


def write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def directory_readmes(folder, description_en, description_zh):
    names = sorted(p.name for p in folder.iterdir() if p.is_file() and not p.name.startswith("README"))
    children = sorted(p.name for p in folder.iterdir() if p.is_dir())
    for zh in (False, True):
        filename = "README_ZH.md" if zh else "README.md"
        lines = ["# " + folder.name, "", "[English](README.md) | 中文" if zh else "English | [中文](README_ZH.md)", "", "<!-- directory-readme: v1 -->", "", description_zh if zh else description_en, ""]
        lines += [f"- [{name}]({name})" for name in names]
        lines += [f"- [{name}/]({name}/{'README_ZH.md' if zh else 'README.md'})" for name in children]
        (folder / filename).write_text("\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DATASET / "pack")
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        parser.error("Output already exists. Use a new version/output directory; do not overwrite frozen data.")
    all_rows = {split: read_authored(split) for split in EXPECTED}
    ids = [r["segment_id"] for rows in all_rows.values() for r in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate segment IDs")
    glossary = json.loads((DATASET / "glossary.json").read_text())
    prompt = json.loads((ROOT / "prompts/translation_v1.json").read_text())
    output.mkdir(parents=True)
    annotations, comparison = [], []
    for split, rows in all_rows.items():
        random.Random(42).shuffle(rows)
        write_jsonl(output / "canonical" / f"{split}.jsonl", rows)
        for row in rows:
            challenge = CHALLENGE_MODULES.get(row["leakage_group_id"], (None, None))[1]
            annotations.append({
                "segment_id": row["segment_id"], "split": split,
                "difficulty": "challenge" if challenge else ("retention_control" if split == "control" else "routine"),
                "challenge_type": challenge,
                "expected_terms": term_annotations(row, glossary["terms"]),
                "difficulty_calibrated_on_model_outputs": False,
                "reference_independent_human_review": False,
            })
        if split in ("train", "valid"):
            messages = []
            for row in rows:
                user = string.Template(prompt["user_template"]).substitute(**row)
                messages.append({"messages": [
                    {"role": "system", "content": prompt["system"]},
                    {"role": "user", "content": user},
                    {"role": "assistant", "content": row["target"]},
                ]})
            write_jsonl(output / "mlx" / f"{split}.jsonl", messages)
        else:
            inputs = [{key: row[key] for key in ("segment_id", "source_lang", "target_lang", "source", "module", "context", "speaker")} for row in rows]
            write_jsonl(output / "eval_inputs" / f"{split}.jsonl", inputs)
            write_jsonl(output / "eval_gold" / f"{split}.jsonl", [{"segment_id": row["segment_id"], "reference": row["target"], "reference_origin": "assistant_authored_synthetic_not_human_gold"} for row in rows])
            for row in rows:
                comparison.append({
                    "segment_id": row["segment_id"], "split": split,
                    "status": "TEMPLATE_NOT_RUN", "condition": None,
                    "base_translation": None, "lora_translation": None,
                    "frontier_1_translation": None, "frontier_2_translation": None,
                    "scores": None, "costs": None,
                })
    write_jsonl(output / "annotations.jsonl", annotations)
    write_jsonl(output / "comparison.template.jsonl", comparison)
    source_paths = list((DATASET / "authoring").glob("*.txt")) + [DATASET / "glossary.json", DATASET / "project_brief.md", ROOT / "prompts/translation_v1.json", Path(__file__).resolve()]
    manifest = {
        "dataset_id": "LANTERN_REACH_SYNTH_V01", "version": "0.1",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "state": "PREPARED_NOT_TRAINED", "split_assignment": "Author-designated independent scene/task families before any baseline calls; export order shuffled with seed 42.",
        "record_counts": {k: len(v) for k, v in all_rows.items()},
        "group_counts": {k: len({r['leakage_group_id'] for r in v}) for k, v in all_rows.items()},
        "test_strata": {"routine": 30, "challenge": 30},
        "module_counts": {k: dict(Counter(r["module"] for r in v)) for k, v in all_rows.items()},
        "synthetic": True, "independent_human_gold": False,
        "selection_on_baseline_errors": False, "model_generation_calls": 0,
        "scope": "Pilot of learning synthetic project conventions, new-scene transfer and ordinary-sense retention; not evidence about real-client quality.",
        "runtime_limit": "MLX messages are exported, but the trainer must enforce non-thinking template arguments and assistant-only masking; generic ChatDataset defaults are not certified.",
        "source_files": [{"path": str(p.relative_to(ROOT)), "bytes": p.stat().st_size, "sha256": sha256(p)} for p in sorted(source_paths)],
        "files": [{"path": str(p.relative_to(output)), "bytes": p.stat().st_size, "sha256": sha256(p)} for p in sorted(output.rglob("*.jsonl"))],
    }
    (output / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    descriptions = {
        "canonical": ("Canonical bilingual rows by split. Never feed test/control targets to a trainer.", "按切分保存的规范双语数据；不得将 test/control 译文送入训练器。"),
        "mlx": ("Only train and valid chat messages. Token-template and masking compatibility still require runtime verification.", "仅包含 train 和 valid 的聊天格式。模板与 loss 遮罩仍需训练后端核实。"),
        "eval_inputs": ("Source-side test/control inputs with no reference translations or scoring labels.", "仅含源侧信息的 test/control 输入，无参考译文或评分标签。"),
        "eval_gold": ("Synthetic references for the evaluator only. These are not independent human gold translations.", "只供评测使用的合成参考译文，并非独立人工金标。"),
    }
    for name, (en, zh) in descriptions.items():
        directory_readmes(output / name, en, zh)
    directory_readmes(output, "Versioned synthetic pilot. comparison.template.jsonl contains null placeholders, not experiment results.", "分版本保存的合成预实验数据。comparison.template.jsonl 中为 null 占位，尚无模型结果。")
    print(json.dumps({"output": str(output), "rows": manifest["record_counts"], "test_strata": manifest["test_strata"], "model_calls": 0}, ensure_ascii=False))


if __name__ == "__main__":
    main()
