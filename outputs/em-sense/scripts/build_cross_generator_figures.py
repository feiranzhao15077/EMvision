"""Build publication-ready figures from the verified cross-generator result."""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "data" / "cross_generator" / "results.json"
OUTPUT = ROOT / "docs" / "figures"


def error(summary):
    low, high = summary["ci95"]
    return [summary["mean"] - low, high - summary["mean"]]


def save(fig, stem):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for suffix, kwargs in ((".png", {"dpi": 400}), (".pdf", {}), (".svg", {})):
        fig.savefig(OUTPUT / f"{stem}{suffix}", bbox_inches="tight",
                    facecolor="white", **kwargs)
    plt.close(fig)


def main():
    result = json.loads(RESULTS.read_text(encoding="utf-8"))
    condition = result["config"]["fp_ghz"].index(9.5)
    domain = "joint_holdout"
    models, model_names = ["mlp", "svm", "rf"], ["MLP", "SVM", "RF"]
    keys = ["cross_channel_gap", "generator_gap", "cross_parameter_gap"]
    labels = ["Channel mismatch", "Generator mismatch", "Parameter shift"]
    colors = ["#0072B2", "#E69F00", "#D55E00"]

    fig, ax = plt.subplots(figsize=(7.4, 4.6), constrained_layout=True)
    x, width = np.arange(len(models)), 0.24
    for offset, (key, label, color) in enumerate(zip(keys, labels, colors)):
        summaries = [result["decomposition"][model][domain][condition][key]
                     for model in models]
        values = [item["mean"] for item in summaries]
        errors = np.asarray([error(item) for item in summaries]).T
        positions = x + (offset - 1) * width
        ax.bar(positions, values, width=width, color=color, label=label,
               edgecolor="black", linewidth=0.6)
        ax.errorbar(positions, values, yerr=errors, fmt="none", color="black",
                    capsize=3, linewidth=1.0)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_xticks(x, model_names)
    ax.set_ylabel("Paired Macro-F1 difference")
    ax.set_title("Cross-generator gap decomposition: joint holdout, $f_p=9.5$ GHz")
    ax.legend(frameon=False, ncol=3, loc="upper center")
    ax.text(0.01, 0.02, "Mean and 95% Student-t CI across six synthetic seeds.",
            transform=ax.transAxes, fontsize=8, va="bottom")
    save(fig, "fig9_cross_generator_decomposition")

    arms = ["continuous_source_fixed", "continuous_channel_adapted",
            "sparse_channel_adapted", "sparse_full_oracle",
            "permuted_continuous_source"]
    arm_names = ["Cont. fixed", "Cont. channel", "Sparse channel",
                 "Sparse oracle", "Permuted"]
    fig, ax = plt.subplots(figsize=(7.6, 4.6), constrained_layout=True)
    x = np.arange(len(arms))
    for model, name, color, marker in zip(
            models, model_names, ["#0072B2", "#009E73", "#CC79A7"],
            ["o", "s", "^"]):
        summaries = [result["by_model"][model][arm][domain]["macro_f1"][condition]
                     for arm in arms]
        values = [item["mean"] for item in summaries]
        errors = np.asarray([error(item) for item in summaries]).T
        ax.errorbar(x, values, yerr=errors, label=name, color=color, marker=marker,
                    linewidth=1.6, markersize=5, capsize=3)
    ax.axhline(result["config"]["chance_macro_f1"], color="#6C757D",
               linestyle="--", linewidth=1.0, label="Chance reference")
    ax.set_xticks(x, arm_names, rotation=15, ha="right")
    ax.set_ylabel("Macro-F1 on sparse-generator test data")
    ax.set_ylim(0, 1.08)
    ax.set_title("Matched generator and parameters recover synthetic learnability")
    ax.legend(frameon=False, ncol=2, loc="upper left")
    ax.text(0.99, 0.02, "Simulation-only; sparse oracle is not physical truth.",
            transform=ax.transAxes, fontsize=8, ha="right", va="bottom")
    save(fig, "fig10_cross_generator_arms")


if __name__ == "__main__":
    main()
