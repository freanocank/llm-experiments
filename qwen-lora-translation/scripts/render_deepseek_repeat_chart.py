"""Render the frozen ten-round DeepSeek development-set repeat readout."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    summary = json.loads(args.summary.read_text(encoding="utf-8"))
    rounds = summary["per_round"]
    assert len(rounds) == 10 and [r["round"] for r in rounds] == list(range(1, 11))
    args.output.mkdir(parents=True, exist_ok=False)

    local_comet = rounds[0]["COMET"] + summary["local_depth32_rank8_minus_each_deepseek_round"]["COMET"][0]
    local_bleu = rounds[0]["BLEU"] + summary["local_depth32_rank8_minus_each_deepseek_round"]["BLEU"][0]
    original = summary["original_round_retained_separately"]

    fig, axes = plt.subplots(2, 1, figsize=(10, 6.3), sharex=True, constrained_layout=True)
    x = [r["round"] for r in rounds]
    for ax, metric, local, unit in [
        (axes[0], "COMET", local_comet, "score"),
        (axes[1], "BLEU", local_bleu, "corpus score"),
    ]:
        values = [r[metric] for r in rounds]
        ax.plot(x, values, color="#2c67a4", marker="o", linewidth=2.0, label="DeepSeek repeat")
        ax.axhline(original[metric], color="#66829c", linestyle="--", linewidth=1.5, label="Original DeepSeek round")
        ax.axhline(local, color="#b45037", linestyle="-.", linewidth=1.7, label="Local Qwen rank8 / 32 blocks")
        lo = min(values + [original[metric], local])
        hi = max(values + [original[metric], local])
        pad = (hi - lo) * 0.18 or 0.01
        ax.set_ylim(lo - pad, hi + pad)
        ax.set_ylabel(f"{metric} ({unit})")
        ax.grid(alpha=0.25)
    axes[0].legend(loc="lower left", ncol=2, fontsize=8)
    axes[1].set_xticks(x)
    axes[1].set_xlabel("Additional API round on the same 200 development records")
    fig.suptitle("DeepSeek Flash output variation at temperature 0", fontsize=13)
    chart = args.output / "ten-rounds.png"
    fig.savefig(chart, dpi=180)
    plt.close(fig)

    receipt = {
        "scope": "development validation; not ten independent datasets",
        "source_summary": str(args.summary),
        "source_sha256": sha256(args.summary),
        "chart": chart.name,
        "chart_sha256": sha256(chart),
        "plotting_source_sha256": sha256(Path(__file__)),
    }
    (args.output / "chart-receipt.json").write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
