"""Read-only CPU audit of cached development scores; no model/API inference."""
import csv
import hashlib
import json
import math
import statistics
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from sacrebleu.metrics import BLEU, CHRF

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
BLEU_METRIC = BLEU(tokenize="zh", smooth_method="exp", effective_order=False)
CHRF_METRIC = CHRF(char_order=6, word_order=0, beta=2)

def read(path):
    return json.loads(path.read_text())

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

canonical = read(ROOT / "reports/validation-2026-09-22-v2/comparison.local.json")
by_id = {r["segment_id"]: r for r in canonical}
assert len(canonical) == len(by_id) == 200
results, files, manifests = [], {}, []

def audit_folder(folder):
    for name in ("analysis-manifest.json", "manifest.json"):
        path = folder / name
        if not path.exists():
            continue
        d = read(path)
        entries = d.get("files", [])
        if not isinstance(entries, list):
            continue
        checked = 0
        for item in entries:
            if "path" not in item or "sha256" not in item:
                continue
            fp = folder / item["path"]
            assert sha(fp) == item["sha256"], fp
            checked += 1
        manifests.append({"path": str(path.relative_to(ROOT)), "sha256": sha(path), "checked_files": checked})

def add(folder_name, arms, category="condition0"):
    folder = ROOT / "reports" / folder_name
    audit_folder(folder)
    sp, cp = folder / "summary.json", folder / "comparison.local.json"
    summary, rows = read(sp), read(cp)
    metrics = summary.get("metrics") or summary.get("aggregate_metrics") or summary["splits"]["valid"]["aggregate_metrics"]
    assert len(rows) == len({r["segment_id"] for r in rows}) == 200
    assert set(r["segment_id"] for r in rows) == set(by_id)
    for row in rows:
        base = by_id[row["segment_id"]]
        assert all(row[k] == base[k] for k in ("source", "reference", "group_id")), row["segment_id"]
    for arm, text_arm in arms:
        texts = [r[text_arm] for r in rows]
        refs = [r["reference"] for r in rows]
        scores = [r[text_arm + "_COMET"] for r in rows]
        assert all(isinstance(t, str) and t.strip() for t in texts)
        assert all(math.isfinite(s) for s in scores)
        computed = {
            "COMET": statistics.fmean(scores),
            "BLEU": BLEU_METRIC.corpus_score(texts, [refs]).score,
            "chrF": CHRF_METRIC.corpus_score(texts, [refs]).score,
        }
        assert all(abs(computed[m] - metrics[m][arm]) < 1e-8 for m in computed), (folder_name, arm, computed)
        results.append({"report": folder_name, "arm": arm, "category": category, "records": 200, **computed})
    for p in (sp, cp):
        files[str(p.relative_to(ROOT))] = sha(p)

add("validation-2026-09-22-v2", [(a, a) for a in ("base", "sft", "deepseek")])
add("sft-ablation-2026-09-22", [(a, a) for a in ("rank16", "lr5e6")])
add("sft-factorial-20260922", [("rank16_lr5e6", "rank16_lr5e6")])
add("sft-epochs-2026-09-22", [(a, a) for a in ("sft_2", "sft_3", "sft_4")])
for suffix in ("fresh", "continue", "rank16", "lr1e5", "lr2p5e6", "depth32", "depth32_rank16", "depth32_lore_ui"):
    arm = "expanded_" + suffix
    add(f"sft-expanded-{arm}-20260923", [(arm, arm)])
for folder, arm in (
    ("sft-v2-rank16-resumed-20260924", "expanded_depth32_lore_ui_rank16"),
    ("sft-v2-rank32-20260924", "expanded_depth32_lore_ui_rank32"),
    ("sft-luna-selection-20260923", "luna_selection_only"),
):
    add(folder, [(arm, arm)])
add("sft-v2-rank16-epochs-20260924", [(a, a) for a in ("epoch_1p0", "epoch_1p25", "epoch_1p5")])
for arm in "CDF":
    add(f"metricx-grpo-{arm.lower()}-20260923", [(arm, arm)], "grpo_preselected")
for path in sorted((ROOT / "reports").glob("metricx-checkpoint-preview-20260923-*/summary.json")):
    add(path.parent.name, [("candidate", "candidate")], "grpo_observed_checkpoint")
add("shared-assets-valid-20260924", [(a + n, a + n) for a in "ABCDEF" for n in "01"], "shared_assets_matrix")

repeat_dir = ROOT / "reports/deepseek-repeat-scores-20260923"
audit_folder(repeat_dir)
repeat = read(repeat_dir / "summary.json")
assert repeat["new_complete_rounds"] == 10 and repeat["records_per_round"] == 200
for m in ("COMET", "BLEU", "chrF"):
    assert abs(statistics.fmean(r[m] for r in repeat["per_round"]) - repeat["ten_round_statistics"][m]["mean"]) < 1e-10
files[str((repeat_dir / "summary.json").relative_to(ROOT))] = sha(repeat_dir / "summary.json")
results.append({"report": repeat_dir.name, "arm": "deepseek_mean10", "category": "ten_round_mean", "records": 200, **{m: repeat["ten_round_statistics"][m]["mean"] for m in ("COMET", "BLEU", "chrF")}})

gdir = ROOT / "runs/2026-09-24_metricx_strong_sft_grpo_g_01"
log = (gdir / "logs/train_steps.jsonl").read_bytes()
log = log[:log.rfind(b"\n") + 1]
(OUT / "G-train-prefix.jsonl").write_bytes(log)
steps = [json.loads(line) for line in log.splitlines()]
assert [s["step"] for s in steps] == list(range(1, len(steps) + 1))
g_checkpoints = []
for path in sorted((gdir / "outputs").glob("valid_step_*.local.json")):
    d = read(path)
    rows = d["rows"]
    assert len(rows) == len({r["segment_id"] for r in rows}) == 200
    assert set(r["segment_id"] for r in rows) == set(by_id)
    texts = [r["raw_text"] for r in rows]
    refs = [by_id[r["segment_id"]]["reference"] for r in rows]
    assert abs(BLEU_METRIC.corpus_score(texts, [refs]).score - d["BLEU"]) < 1e-8
    assert abs(CHRF_METRIC.corpus_score(texts, [refs]).score - d["chrF"]) < 1e-8
    assert abs(statistics.fmean(r["MetricX"] for r in rows) - d["mean_MetricX"]) < 1e-8
    g_checkpoints.append({k: d[k] for k in ("step", "mean_MetricX", "BLEU", "chrF", "records", "caps")})
    files[str(path.relative_to(ROOT))] = sha(path)

now = datetime.now(timezone.utc).isoformat()
ps = subprocess.run(["ps", "-p", "16642,17568,17569,23312", "-o", "pid,ppid,etime,time,%cpu,rss,state,command"], text=True, capture_output=True, check=True).stdout
low_state = read(ROOT / "reports/sft-v2-low-lr-queue-20260924/state.json")
snapshot = {"captured_at_utc": now, "scope": "200 development rows; no final test/challenge; cached scores only", "records": 200, "groups": len({r["group_id"] for r in canonical}), "results": results, "source_sha256": files, "manifest_checks": manifests, "g": {"completed_groups": len(steps), "total_groups": 1003, "last_step": steps[-1], "log_prefix_sha256": sha(OUT / "G-train-prefix.jsonl"), "checkpoints": g_checkpoints, "final_COMET_available": (ROOT / "reports/strong-sft-grpo-g-20260924/summary.json").exists()}, "low_lr_state": low_state, "actual_processes": ps, "limitations": ["Per-direction observed maxima do not replace predeclared checkpoint selections.", "One seed per training configuration; repeated development exploration.", "DeepSeek repeat manifest and round-score averages were rechecked; no neural rescoring or API calls."]}
(OUT / "verified-snapshot.json").write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n")
with (OUT / "all-scores.csv").open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(results[0])); w.writeheader(); w.writerows(results)
print(json.dumps({"saved": str(OUT), "score_rows_checked": len(results), "manifest_files_checked": sum(m["checked_files"] for m in manifests), "G_groups": len(steps), "G_checkpoints": g_checkpoints, "low_lr_state": low_state, "captured_at_utc": now}, ensure_ascii=False, indent=2))
