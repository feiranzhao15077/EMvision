"""Build publication-ready figures from the verified adaptation-gap result."""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "data" / "adaptation_gap" / "results.json"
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
    primary = result["primary"]
    labels = ["Channel\nmismatch", "Parameter\nshift", "Empirical\nlearnability", "Conservative\nbaseline"]
    keys = ["channel_gap", "parameter_gap", "empirical_learnability", "conservative_baseline"]
    values = [primary[key]["mean"] for key in keys]
    errors = np.asarray([error(primary[key]) for key in keys]).T

    fig, ax = plt.subplots(figsize=(7.2, 4.4), constrained_layout=True)
    colors = ["#0072B2", "#D55E00", "#009E73", "#6C757D"]
    x = np.arange(len(keys))
    ax.bar(x, values, color=colors, edgecolor="black", linewidth=0.7)
    ax.errorbar(x, values, yerr=errors, fmt="none", color="black", capsize=4,
                linewidth=1.2, label="95% Student-t CI (n=6)")
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_xticks(x, labels)
    ax.set_ylabel("Macro-F1 difference or baseline")
    ax.set_ylim(0, 0.85)
    ax.set_title("Adaptation-gap decomposition: MLP, joint holdout, $f_p=9.5$ GHz")
    ax.legend(frameon=False, loc="upper right")
    ax.text(0.02, 0.02, "Simulation-only; oracle is a diagnostic empirical ceiling.",
            transform=ax.transAxes, fontsize=8, va="bottom")
    save(fig, "fig7_adaptation_gap_primary")

    models = ["mlp", "svm", "rf"]
    names = ["MLP", "SVM", "RF"]
    summaries = [
        result["decomposition"][model]["joint_holdout"][condition]["augmentation_recovery"]
        for model in models
    ]
    recovery = [summary["mean"] for summary in summaries]
    recovery_error = np.asarray([error(summary) for summary in summaries]).T
    fig, ax = plt.subplots(figsize=(6.4, 4.2), constrained_layout=True)
    x = np.arange(len(models))
    ax.bar(x, recovery, color=["#0072B2", "#009E73", "#CC79A7"],
           edgecolor="black", linewidth=0.7)
    ax.errorbar(x, recovery, yerr=recovery_error, fmt="none", color="black",
                capsize=4, linewidth=1.2)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.axhline(1, color="#6C757D", linewidth=0.8, linestyle="--")
    ax.set_xticks(x, names)
    ax.set_ylabel("Augmentation recovery ratio")
    ax.set_ylim(-0.2, 1.1)
    ax.set_title("Recovery is classifier-dependent: joint holdout, $f_p=9.5$ GHz")
    ax.text(0.02, 0.02, "Unclipped paired ratio; dashed line = complete recovery.",
            transform=ax.transAxes, fontsize=8, va="bottom")
    save(fig, "fig8_adaptation_recovery_by_model")


if __name__ == "__main__":
    main()
