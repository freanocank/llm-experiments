"""Standalone scientific figures built only from persisted radial measurements."""
from __future__ import annotations

from collections import defaultdict
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


COLORS = {0.5: "#187b8d", 2.0: "#bb4d30"}


def save(fig, folder, name):
    fig.savefig(folder / f"{name}.png", dpi=180, bbox_inches="tight")
    fig.savefig(folder / f"{name}.svg", bbox_inches="tight")
    plt.close(fig)


def make_figures(run, output, grouped):
    folder = output / "figures"
    folder.mkdir()
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "figure.facecolor": "white"})
    exploration(folder, grouped)
    validation(folder, grouped)
    trajectories(run, folder)
    prefixes(run, folder)


def exploration(folder, grouped):
    rows = [r for r in grouped if r["phase"] == "exploration"]
    layers, scales = sorted({r["layer"] for r in rows}), sorted({r["alpha"] for r in rows})
    fig, axes = plt.subplots(1, 2, figsize=(10, 5), layout="constrained")
    for ax, field, title in zip(axes, ["mean_abs_delta_sum_margin", "mean_delta_sum_margin"],
                               ["Mean absolute change (selection rule)", "Mean signed change (accepted minus competing)"]):
        matrix = np.array([[next(r[field] for r in rows if r["layer"] == layer and r["alpha"] == scale) for scale in scales] for layer in layers])
        limit = max(float(np.max(np.abs(matrix))), 1e-12)
        im = ax.imshow(matrix, aspect="auto", cmap="viridis" if field.startswith("mean_abs") else "RdBu_r",
                       vmin=0 if field.startswith("mean_abs") else -limit, vmax=limit)
        ax.set(xticks=range(len(scales)), xticklabels=scales, yticks=range(len(layers)), yticklabels=layers,
               xlabel="Positive radial scale alpha", ylabel="Decoder layer (zero based)", title=title)
        fig.colorbar(im, ax=ax, shrink=0.85, label="Delta total candidate log-probability margin")
    fig.suptitle("Exploration: 36 sentences / 6 lemmas; identity rows reuse clean baselines", fontsize=12)
    save(fig, folder, "exploration")


def validation(folder, grouped):
    rows = [r for r in grouped if r["phase"] == "validation"]
    settings = sorted({(r["layer"], r["alpha"]) for r in rows})
    kinds = ["target", "function_word", "readout"]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.3), layout="constrained")
    for ax, field, title in zip(axes, ["mean_delta_sum_margin", "mean_delta_mean_margin"],
                               ["Total candidate score margin", "Per-token mean candidate score margin"]):
        for index, (layer, alpha) in enumerate(settings):
            values = [next(r[field] for r in rows if r["layer"] == layer and r["alpha"] == alpha and r["position"] == kind) for kind in kinds]
            ax.bar(np.arange(3) + (index - 0.5) * 0.34, values, 0.32, label=f"L{layer}, alpha={alpha}", color=["#187b8d", "#bb4d30"][index])
        ax.axhline(0, color="#687580", lw=0.7)
        ax.set(xticks=range(3), xticklabels=["Target word", "Function word", "Readout"], ylabel="Mean paired delta versus clean", title=title)
        ax.legend(frameon=False)
    fig.suptitle("Held-out validation: 24 sentences / 4 lemmas; descriptive means, no quality inference", fontsize=11)
    save(fig, folder, "validation")


def trajectories(run, folder):
    traces = [json.loads(p.read_text()) for p in sorted((run / "traces").glob("*.json"))]
    nodes = [f"{layer}:{stage}" for layer in range(28) for stage in
             ["block_input", "input_norm", "attention", "attention_residual", "mlp", "block_output"]]
    nodes += ["final:before_norm", "final:after_norm"]
    data = defaultdict(list)
    for trace in traces:
        for row in trace["measurements"]:
            data[trace["alpha"], row["node"], row["role"]].append(row)
    fig, axes = plt.subplots(3, 1, figsize=(10, 8), sharex=True, layout="constrained")
    metrics = [("source", "norm_ratio", "Source residual / module output norm ratio"),
               ("source", "cosine", "Source cosine with clean"),
               ("readout", "l2_difference", "Readout L2 difference from clean")]
    for ax, (role, metric, label) in zip(axes, metrics):
        for alpha in [0.5, 2.0]:
            values = [float(np.mean([row[metric] for row in data[alpha, node, role]])) for node in nodes]
            ax.plot(range(len(nodes)), values, color=COLORS[alpha], label=f"alpha={alpha}", lw=1.1)
        ax.axvline(nodes.index("15:block_input"), color="#727e86", ls="--", lw=0.9)
        ax.set_ylabel(label)
        ax.grid(axis="y", alpha=0.18)
    ticks = [nodes.index(f"{layer}:block_input") for layer in [0, 7, 15, 23, 27]] + [len(nodes) - 1]
    axes[-1].set(xticks=ticks, xticklabels=["L0", "L7", "L15 intervention", "L23", "L27", "Final norm"],
                 xlabel="Ordered decoder stages: input / norm / attention / residual / MLP / output")
    axes[0].legend(frameon=False, loc="upper left")
    fig.suptitle("Six smoke sentences: mean module trajectories under L15 source scaling", fontsize=12)
    save(fig, folder, "trajectories")


def prefixes(run, folder):
    probes = [json.loads(line) for line in (run / "prefix-probes.jsonl").read_text().splitlines()]
    values = defaultdict(list)
    for probe in probes:
        for row in probe["probe"]:
            values[probe["alpha"], len(row["prefix_token_ids"])].append(row["kl_clean_to_changed"])
    fig, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
    for alpha in [0.5, 2.0]:
        counts = sorted(count for a, count in values if a == alpha)
        means = [float(np.mean(values[alpha, count])) for count in counts]
        ax.plot(counts, means, marker="o", color=COLORS[alpha], label=f"alpha={alpha}")
        for count, mean in zip(counts, means):
            ax.annotate(f"n={len(values[alpha, count])}", (count, mean), xytext=(0, 7 if alpha == 0.5 else -15),
                        textcoords="offset points", ha="center", fontsize=8)
    ax.set(xlabel="Identical baseline-generated prefix tokens supplied to both branches", ylabel="Mean KL(clean || changed)",
           title="L15 source scaling under a shared continuation prefix")
    ax.legend(frameon=False)
    ax.grid(alpha=0.18)
    save(fig, folder, "shared-prefix")
