"""Descriptive paired analysis of a verified radial experiment; no model calls."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import shutil

import numpy as np


def load_lines(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def write_csv(path, rows):
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def auxiliary_label(case, text):
    correct = any(form in text for form in case["accepted_sense_examples"])
    other = any(form in text for form in case["competing_sense_examples"])
    label = "both" if correct and other else "accepted_form" if correct else "competing_form" if other else "unmatched"
    compact = text.strip().rstrip("。.!！")
    format_match = compact in case["accepted_sense_examples"] + case["competing_sense_examples"]
    return label, format_match


def chinese_short(text):
    compact = text.strip(" \n\t\r。.!！?？\"'“”‘’")
    return 1 <= len(compact) <= 8 and all("\u4e00" <= char <= "\u9fff" for char in compact)


def aggregate(rows, case_map, baselines):
    deltas = [r.get("delta_candidate_margin", 0.0) for r in rows]
    means = [r.get("delta_mean_candidate_margin", 0.0) for r in rows]
    labels = Counter(auxiliary_label(case_map[r["sample_id"]], r["generation"]["text"])[0] for r in rows)
    baseline_labels = Counter(auxiliary_label(case_map[r["sample_id"]], baselines[r["sample_id"]]["generation"]["text"])[0] for r in rows)
    return {"cases": len(rows), "lemmas": len({r["lemma"] for r in rows}),
            "mean_delta_sum_margin": float(np.mean(deltas)), "mean_abs_delta_sum_margin": float(np.mean(np.abs(deltas))),
            "mean_delta_mean_margin": float(np.mean(means)),
            "token_output_changed": sum(r.get("output_changed", False) for r in rows),
            "decoded_text_changed": sum(r["generation"]["text"] != baselines[r["sample_id"]]["generation"]["text"] for r in rows),
            "mean_first_token_kl": float(np.mean([r.get("distribution_vs_baseline", {}).get("kl_clean_to_changed", 0.0) for r in rows])),
            "baseline_accepted_form": baseline_labels["accepted_form"], "accepted_form": labels["accepted_form"],
            "competing_form": labels["competing_form"], "both_forms": labels["both"], "unmatched": labels["unmatched"],
            "standalone_form_match": sum(auxiliary_label(case_map[r["sample_id"]], r["generation"]["text"])[1] for r in rows),
            "chinese_short_answer": sum(chinese_short(r["generation"]["text"]) for r in rows),
            "baseline_chinese_short_answer": sum(chinese_short(baselines[r["sample_id"]]["generation"]["text"]) for r in rows),
            "length_cap": sum(r["generation"]["stop_reason"] == "length_cap" for r in rows)}


def summarize(rows, cases):
    case_map = {case["id"]: case for case in cases}
    baselines = {r["sample_id"]: r for r in rows if r["phase"] == "baseline"}
    groups, lemma_groups = defaultdict(list), defaultdict(list)
    for row in rows:
        if row["phase"] in {"exploration", "validation"}:
            groups[row["phase"], row["condition_kind"], row["layer"], row["alpha"]].append(row)
            if row["phase"] == "validation":
                lemma_groups[row["condition_kind"], row["layer"], row["alpha"], row["lemma"]].append(row)
    grouped = [{"phase": phase, "position": kind, "layer": layer, "alpha": alpha, **aggregate(values, case_map, baselines)}
               for (phase, kind, layer, alpha), values in sorted(groups.items())]
    lemmas = [{"position": kind, "layer": layer, "alpha": alpha, "lemma": lemma, **aggregate(values, case_map, baselines)}
              for (kind, layer, alpha, lemma), values in sorted(lemma_groups.items())]
    review = []
    for row in rows:
        case = case_map[row["sample_id"]]
        label, form = auxiliary_label(case, row["generation"]["text"])
        review.append({"record_id": row["record_id"], "sample_id": row["sample_id"], "split": row["split"],
                       "source": case["source"], "canonical_correct": case["canonical_correct"], "canonical_competing": case["canonical_competing"],
                       "phase": row["phase"], "position": row["condition_kind"], "layer": row["layer"], "alpha": row["alpha"],
                       "reused_baseline": row["reused_baseline"], "text": row["generation"]["text"],
                       "raw_text": row["generation"]["raw_text"], "stop_reason": row["generation"]["stop_reason"],
                       "candidate_sum_margin": row["candidate_margin"], "candidate_mean_margin": row["mean_candidate_margin"],
                       "delta_sum_margin": row.get("delta_candidate_margin", 0.0),
                       "delta_mean_margin": row.get("delta_mean_candidate_margin", 0.0),
                       "auxiliary_label": label, "standalone_form_match": form, "human_label": "", "human_notes": ""})
    return grouped, lemmas, review


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--validation", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    verification = json.loads(args.validation.read_text())
    if verification["status"] != "PASS":
        raise ValueError("Independent verification must pass before analysis")
    args.output.mkdir(parents=True, exist_ok=False)
    rows, cases = load_lines(args.run / "results.jsonl"), load_lines(args.run / "frozen/cases.jsonl")
    grouped, lemmas, review = summarize(rows, cases)
    selection = json.loads((args.run / "selection.json").read_text())
    protocol = json.loads((args.run / "frozen/protocol.json").read_text())
    summary = {"run_id": args.run.name, "model": protocol["model_id"], "dtype": protocol["dtype"], "device": protocol["device"],
               "unique_cases": len(cases), "unique_lemmas": len({c["lemma"] for c in cases}),
               "phase_counts": dict(Counter(r["phase"] for r in rows)), "reused_identity_records": sum(r["reused_baseline"] for r in rows),
               "baseline_auxiliary": dict(Counter(r["auxiliary_label"] for r in review if r["phase"] == "baseline")),
               "baseline_chinese_short_answers": sum(chinese_short(r["generation"]["text"]) for r in rows if r["phase"] == "baseline"),
               "exploration_taskability": json.loads((args.run / "taskability.json").read_text()) if (args.run / "taskability.json").exists() else None,
               "selection": selection["selected"], "validation": [g for g in grouped if g["phase"] == "validation"],
               "unit": "24 validation sentences nested in 4 held-out lemmas; descriptive statistics, no independent-sentence significance claim",
               "candidate_score_limit": "Total and mean log probabilities are both shown; candidate lengths may differ. Neither is calibrated word-sense probability.",
               "semantic_label_limit": "Accepted-form substring matching is an auxiliary diagnostic, not independent human translation assessment.",
               "results_sha256": hashlib.sha256((args.run / "results.jsonl").read_bytes()).hexdigest()}
    write_csv(args.output / "condition-summary.csv", grouped)
    write_csv(args.output / "validation-by-lemma.csv", lemmas)
    write_csv(args.output / "all-output-review.csv", review)
    (args.output / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
    shutil.copy2(args.validation, args.output / "independent-validation.json")
    shutil.copy2(__file__, args.output / "analysis-code.py")
    for name in ["plot_run.py", "validate_run.py"]:
        shutil.copy2(Path(__file__).with_name(name), args.output / name)
    (args.output / "analysis-provenance.json").write_text(json.dumps({
        "results_sha256": summary["results_sha256"],
        "selection_sha256": hashlib.sha256((args.run / "selection.json").read_bytes()).hexdigest(),
        "validation_sha256": hashlib.sha256(args.validation.read_bytes()).hexdigest(),
        "source_files": {name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
                         for name in ["analyze_run.py", "plot_run.py", "validate_run.py"]},
        "numpy": np.__version__, "matplotlib": version("matplotlib"),
        "method": "Descriptive paired statistics; frozen selection and lemma-disjoint validation; no significance test or semantic quality certification."
    }, ensure_ascii=False, indent=2) + "\n")
    from plot_run import make_figures
    make_figures(args.run, args.output, grouped)
    write_report(args.output, summary, review)
    print(json.dumps(summary, ensure_ascii=False))


def write_report(output, summary, review):
    validation = sorted([r for r in summary["validation"] if r["position"] == "target"], key=lambda r: (r["alpha"], r["layer"]))
    if summary["exploration_taskability"] is not None:
        task = summary["exploration_taskability"]
        form_en = f"Task form was qualified before interventions: {task['chinese_short_answers']}/36 exploratory baselines met the frozen short-Chinese-output proxy. Across all clean baselines, {summary['baseline_chinese_short_answers']}/60 met that proxy; the held-out subset was {validation[0]['baseline_chinese_short_answer']}/24. This is independent of sense correctness; all cases are retained."
        form_zh = f"干预之前，{task['chinese_short_answers']}/36 条探索基线通过冻结的中文短答形式代理。全部干净基线为 {summary['baseline_chinese_short_answers']}/60，留出部分为 {validation[0]['baseline_chinese_short_answer']}/24。这不代表译义正确；没有筛除个别样本。"
    else:
        form_en = f"Task-validity limitation: only {summary['baseline_chinese_short_answers']}/60 clean baselines satisfy the later short-Chinese-output proxy. The task was not qualified before this run's interventions. Generated word-sense conclusions are unsupported; use the numerical and propagation observations with this limitation."
        form_zh = f"任务有效性限制：干净基线仅 {summary['baseline_chinese_short_answers']}/60 满足后来定义的中文短答形式代理。本批干预前未做任务准入，不能据此得出生成译义结论；数值和传播观察需按这个边界使用。"
    table = "| Layer / alpha | Mean delta total margin | Mean delta mean margin | Text changed / 24 | Accepted-form matches, clean to changed / 24 |\n|---|---:|---:|---:|---:|\n"
    for row in validation:
        table += f"| {row['layer']} / {row['alpha']} | {row['mean_delta_sum_margin']:+.4f} | {row['mean_delta_mean_margin']:+.4f} | {row['decoded_text_changed']} | {row['baseline_accepted_form']} to {row['accepted_form']} |\n"
    table_zh = table.replace("Layer / alpha", "层／倍数").replace("Mean delta total margin", "总分差的平均变化").replace("Mean delta mean margin", "每 token 均分差的平均变化").replace("Text changed / 24", "文本改变／24").replace("Accepted-form matches, clean to changed / 24", "预设词形匹配：基线到干预／24").replace(" to ", " → ")
    examples = sorted([r for r in review if r["phase"] == "validation" and r["position"] == "target"], key=lambda r: -abs(r["delta_sum_margin"]))[:6]
    example_table = "| Sample | Layer / alpha | Raw decoded output | Delta total margin |\n|---|---:|---|---:|\n"
    for row in examples:
        text = row["text"].replace("|", "\\|").replace("\n", " / ")
        example_table += f"| {row['sample_id']} | {row['layer']} / {row['alpha']} | {text} | {row['delta_sum_margin']:+.4f} |\n"
    links = "\n- [Summary](summary.json) and [independent validation](independent-validation.json).\n- [All 1,782 output records with empty human-review columns](all-output-review.csv).\n- [Condition statistics](condition-summary.csv) and [held-out lemma statistics](validation-by-lemma.csv).\n- [Exploration](figures/exploration.png), [position controls](figures/validation.png), [module trajectories](figures/trajectories.png), [shared-prefix KL](figures/shared-prefix.png).\n"
    english = f"""# Residual-norm intervention: descriptive results

English | [中文](README_ZH.md)

Completed on {summary['model']}, unquantized CPU FP32. The original 7B paths failed engineering gates or loading; this is an independently reported smaller-model fallback.

{form_en}

Sixty synthetic cases / ten lemmas produced 1,782 design records: 60 clean baselines, 54 smoke cells, 12 terminal controls, 1,512 exploratory cells and 144 held-out validation interventions. The 252 alpha=1 exploration rows explicitly reuse their baseline. Smoke cases overlap exploration; they are not six extra independent cases.

Selection used only 36 exploratory sentences and was frozen before all validation generation. Validation contains 24 sentences in four held-out lemmas, with target, function-word and readout controls. Layers are zero based. No training or new model download occurred.

{table}
Positive total-margin changes favor the canonical accepted candidate under this scoring rule. They do not establish improved generated translation. Unequal candidate lengths make total and per-token mean margins different measurements. Accepted-form counts are automatic substring diagnostics; no independent human semantic review was performed.

Largest held-out target-position score changes (selection of examples is descriptive, after measurement):

{example_table}
{links}
The full next-token vectors are local attachments indexed by SHA-256; later candidate-token probabilities remain measured raw outputs. The independent validation recomputes first-token probabilities/KL and verifies arithmetic, design coverage, frozen selection and technical checks. It does not repeat model inference or certify semantics. Failed and interrupted batches remain in the run/diagnostic directories. There are only four validation lemmas; no significance or model-general quality claim is made.
"""
    chinese = f"""# 残差模长干预：描述性结果

[English](README.md) | 中文

已在 {summary['model']}、未量化 CPU FP32 上完成。原定 7B 路径在数值检查或加载阶段失败；本批按原方案允许的小模型回退单独报告。

{form_zh}

60 条合成样本、10 个词目，共 1,782 条设计记录：60 条干净基线、54 个短测条件、12 个末层对照、1,512 个探索条件、144 个留出验证干预。其中探索集 252 条 alpha=1 明确复用基线；短测样本与探索集重叠，不增加独立样本数。

仅用 36 条探索样本选择缩小、放大各一个条件，并在生成验证集之前冻结。验证为 4 个留出词目的 24 句，比较目标词、功能词、读出位置。层号从 0 开始。未训练，也未下载新模型。

{table_zh}
总分差增加表示这个评分规则更偏向预设正确候选，不等于生成译文变好。候选长度可能不同，因此总 log 概率差和每 token 平均差分别报告。表中的 accepted form 是自动字串匹配，不是人工正确率。

留出目标词条件中分数变化最大的六个样例（测量后挑选，仅作描述）：

{example_table}
{links}
完整下一 token 向量保留在本地并登记 SHA-256。独立核查重算首 token 概率和 KL，核对分数算术、设计覆盖、冻结选择与运行时检查；后续 token 概率保留为原始测量，没有重新调用模型，也未做独立人工语义审核。失败和中断批次单独保留。验证只有四个词目，不据此主张显著性或普遍翻译质量提升。
"""
    (output / "README.md").write_text(english)
    (output / "README_ZH.md").write_text(chinese)


if __name__ == "__main__":
    main()
