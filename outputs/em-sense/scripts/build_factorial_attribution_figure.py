"""Build the verified three-factor attribution figure from formal results."""
import json
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "data" / "factorial_attribution" / "results.json"
OUTPUT = ROOT / "docs" / "figures" / "fig12_factorial_attribution"

FACTOR_KEYS = ["C", "G", "P"]
FACTOR_LABELS = ["Channel\nmatching", "Generator\nmatching", "Parameter\nmatching"]
FACTOR_COLORS = {"C": "#3B82B4", "G": "#E3A018", "P": "#D55E62"}
INTERACTION_KEYS = [
    "CG_given_P0",
    "CG_given_P1",
    "CP_given_G0",
    "CP_given_G1",
    "GP_given_C0",
    "GP_given_C1",
    "three_way",
]
INTERACTION_LABELS = [
    "CG | P=0",
    "CG | P=1",
    "CP | G=0",
    "CP | G=1",
    "GP | C=0",
    "GP | C=1",
    "CGP",
]
PATH_MARKERS = ["o", "s", "^", "D", "P", "X"]
PATH_COLORS = ["#8FA9BD", "#6F91AA", "#557C99", "#B7A67A", "#9B8960", "#756846"]

mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans", "sans-serif"],
    "font.size": 7,
    "axes.spines.right": False,
    "axes.spines.top": False,
    "axes.linewidth": 0.8,
    "pdf.fonttype": 42,
    "svg.fonttype": "none",
})


def asymmetric_error(summary):
    low, high = summary["bootstrap_ci95"]
    return summary["mean"] - low, high - summary["mean"]


def load_verified_result():
    result = json.loads(RESULTS.read_text(encoding="utf-8"))
    if result.get("status") != "complete" or result.get("mode") != "frozen_full":
        raise RuntimeError("formal factorial result is not complete and frozen")
    aggregate = result["aggregate"]
    if len(result["runs"]) != 6:
        raise RuntimeError("expected six complete seed blocks")
    return result, aggregate


def panel_shapley(ax, aggregate):
    x = np.arange(len(FACTOR_KEYS))
    means = np.array([aggregate["shapley"][key]["mean"] for key in FACTOR_KEYS])
    errors = np.array([
        asymmetric_error(aggregate["shapley"][key]) for key in FACTOR_KEYS
    ]).T
    colors = [FACTOR_COLORS[key] for key in FACTOR_KEYS]
    ax.bar(x, means, width=0.62, color=colors, edgecolor="black", linewidth=0.6)
    ax.errorbar(x, means, yerr=errors, fmt="none", color="black",
                capsize=3, linewidth=1.0, zorder=3)
    for index, key in enumerate(FACTOR_KEYS):
        raw = np.asarray(aggregate["shapley"][key]["raw_runs"], dtype=float)
        jitter = np.linspace(-0.12, 0.12, raw.size)
        ax.scatter(index + jitter, raw, s=17, facecolor="white", edgecolor="black",
                   linewidth=0.6, zorder=4)
        ax.text(index, means[index] + errors[1, index] + 0.018,
                f"{means[index]:.3f}", ha="center", va="bottom", fontsize=7)
    ax.axhline(0, color="#444444", linewidth=0.8)
    ax.set_xticks(x, FACTOR_LABELS)
    ax.set_ylabel("Shapley value (Macro-F1)")
    ax.set_ylim(-0.03, max(0.52, float(np.max(means + errors[1])) + 0.07))
    reps = aggregate["bootstrap"]["repetitions"]
    ax.text(0.02, 0.97, f"n=6 seeds; {reps:,} paired seed-block bootstrap",
            transform=ax.transAxes, ha="left", va="top", fontsize=6.5)
    ax.set_title("a  Order-averaged attribution", loc="left", fontweight="bold")


def panel_paths(ax, aggregate):
    path_names = list(aggregate["paths"].keys())
    base_y = {"C": 2.0, "G": 1.0, "P": 0.0}
    offsets = np.linspace(-0.20, 0.20, len(path_names))
    for key in FACTOR_KEYS:
        interpretation = aggregate["interpretation"]["factors"][key]
        low = interpretation["path_mean_min"]
        high = interpretation["path_mean_max"]
        ax.hlines(base_y[key], low, high, color=FACTOR_COLORS[key],
                  linewidth=4.0, alpha=0.35, zorder=1)
        for path_index, path in enumerate(path_names):
            value = aggregate["paths"][path][key]["mean"]
            ax.scatter(value, base_y[key] + offsets[path_index], s=24,
                       marker=PATH_MARKERS[path_index],
                       facecolor=PATH_COLORS[path_index], edgecolor="black",
                       linewidth=0.45, zorder=3,
                       label=path if key == "C" else None)
    ax.axvline(0, color="#444444", linewidth=0.8)
    ax.set_yticks([2, 1, 0], ["Channel", "Generator", "Parameter"])
    ax.set_xlabel("Marginal contribution across factor orders")
    ax.set_xlim(-0.18, 0.88)
    ax.set_ylim(-0.95, 2.48)
    ax.legend(frameon=False, ncol=3, fontsize=6, loc="lower center",
              bbox_to_anchor=(0.5, 0.01),
              handletextpad=0.35, columnspacing=0.75)
    ax.text(0.02, 0.98, "G and P reverse sign across factor orders",
            transform=ax.transAxes, ha="left", va="top", fontsize=6.5)
    ax.set_title("b  Six-order path sensitivity", loc="left", fontweight="bold")


def panel_interactions(ax, aggregate):
    y = np.arange(len(INTERACTION_KEYS))[::-1]
    means = np.array([
        aggregate["interactions"][key]["mean"] for key in INTERACTION_KEYS
    ])
    errors = np.array([
        asymmetric_error(aggregate["interactions"][key])
        for key in INTERACTION_KEYS
    ]).T
    colors = [
        "#7A5195" if key == "three_way"
        else ("#D87932" if value >= 0 else "#4C78A8")
        for key, value in zip(INTERACTION_KEYS, means)
    ]
    ax.axvspan(-0.05, 0.05, color="#E5E7EB", alpha=0.55, zorder=0)
    ax.axvline(0, color="#444444", linewidth=0.8, zorder=1)
    for yi, mean, low_error, high_error, color in zip(
            y, means, errors[0], errors[1], colors):
        ax.errorbar(mean, yi, xerr=np.array([[low_error], [high_error]]),
                    fmt="o", markersize=5, color=color, ecolor=color,
                    capsize=2.5, linewidth=1.1, zorder=3)
    ax.set_yticks(y, INTERACTION_LABELS)
    ax.set_xlabel("Interaction contrast (Macro-F1)")
    ax.set_xlim(-0.34, 0.96)
    ax.set_ylim(-0.65, len(INTERACTION_KEYS) - 0.35)
    three_way = aggregate["interactions"]["three_way"]
    ax.text(three_way["mean"] + 0.025, y[-1],
            f"three-way = {three_way['mean']:.3f}",
            va="center", ha="left", color="#5B2A70", fontweight="bold")
    ax.text(0.99, 0.02,
            "Dots are means; bars are 95% paired seed-block bootstrap intervals.",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=6.5)
    ax.set_title("c  Conditional and three-way interactions",
                 loc="left", fontweight="bold")


def main():
    _, aggregate = load_verified_result()
    fig = plt.figure(figsize=(7.2, 6.2), constrained_layout=True)
    fig.get_layout_engine().set(rect=(0.02, 0.055, 0.99, 0.99),
                                h_pad=0.08, w_pad=0.08)
    grid = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.25])
    panel_shapley(fig.add_subplot(grid[0, 0]), aggregate)
    panel_paths(fig.add_subplot(grid[0, 1]), aggregate)
    panel_interactions(fig.add_subplot(grid[1, :]), aggregate)
    total = aggregate["total_gain"]["mean"]
    fig.text(
        0.5,
        0.012,
        f"Strictly paired MLP simulation; Shapley values sum to endpoint gain "
        f"{total:.3f}. Attribution is not a physical causal decomposition.",
        ha="center",
        va="bottom",
        fontsize=6.5,
    )
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUTPUT.with_suffix(".png"), dpi=600, bbox_inches="tight",
                facecolor="white")
    fig.savefig(OUTPUT.with_suffix(".pdf"), bbox_inches="tight",
                facecolor="white")
    fig.savefig(OUTPUT.with_suffix(".svg"), bbox_inches="tight",
                facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()

