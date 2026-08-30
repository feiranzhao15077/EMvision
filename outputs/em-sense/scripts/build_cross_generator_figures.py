"""Build publication-ready figures from verified cross-generator results."""
import hashlib
import json
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "data" / "cross_generator" / "results.json"
PAIRED_AUDIT = ROOT / "data" / "paired_training_generator_audit" / "results.json"
OUTPUT = ROOT / "docs" / "figures"
T_CRIT_95_N6 = 2.570581835636305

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


def error(summary):
    low, high = summary["ci95"]
    return [summary["mean"] - low, high - summary["mean"]]


def summarize(raw_runs):
    raw = np.asarray(raw_runs, dtype=float)
    if raw.shape != (6,) or not np.all(np.isfinite(raw)):
        raise ValueError("expected six finite seed-level values")
    mean = float(np.mean(raw))
    sd = float(np.std(raw, ddof=1))
    half = T_CRIT_95_N6 * sd / np.sqrt(raw.size)
    return {"raw_runs": raw, "mean": mean, "ci95": [mean - half, mean + half]}


def ordered_path_summaries(result, paired_audit, model, domain, condition):
    decomposition = result["decomposition"][model][domain][condition]
    channel = np.asarray(decomposition["cross_channel_gap"]["raw_runs"], dtype=float)
    generator = np.asarray(
        paired_audit["aggregate"][model]["paired_generator_gap"]["raw_runs"],
        dtype=float,
    )
    total = np.asarray(decomposition["total_oracle_minus_fixed"]["raw_runs"], dtype=float)
    remaining_parameter = total - channel - generator
    if not all(values.shape == (6,) for values in (channel, generator, total)):
        raise ValueError("paired path arrays must contain seeds 0..5")
    np.testing.assert_allclose(
        channel + generator + remaining_parameter,
        total,
        rtol=0.0,
        atol=1e-12,
    )
    return {
        "channel": summarize(channel),
        "paired_generator": summarize(generator),
        "remaining_parameter": summarize(remaining_parameter),
        "total": summarize(total),
    }


def save(fig, stem):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for suffix, kwargs in ((".png", {"dpi": 400}), (".pdf", {}), (".svg", {})):
        fig.savefig(OUTPUT / f"{stem}{suffix}", bbox_inches="tight",
                    facecolor="white", **kwargs)
    plt.close(fig)


def main():
    result = json.loads(RESULTS.read_text(encoding="utf-8"))
    paired_audit = json.loads(PAIRED_AUDIT.read_text(encoding="utf-8"))
    result_sha256 = hashlib.sha256(RESULTS.read_bytes()).hexdigest()
    if paired_audit["source_results_sha256"] != result_sha256:
        raise RuntimeError("paired audit does not reference the locked cross-generator result")
    condition = result["config"]["fp_ghz"].index(9.5)
    domain = "joint_holdout"
    models, model_names = ["mlp", "svm", "rf"], ["MLP", "SVM", "RF"]
    keys = ["channel", "paired_generator", "remaining_parameter"]
    labels = ["Channel step", "Paired generator step", "Remaining parameter step"]
    colors = ["#0072B2", "#E69F00", "#D55E00"]
    ordered = {
        model: ordered_path_summaries(result, paired_audit, model, domain, condition)
        for model in models
    }

    fig, ax = plt.subplots(figsize=(7.2, 4.4), constrained_layout=True)
    x, width = np.arange(len(models)), 0.24
    for offset, (key, label, color) in enumerate(zip(keys, labels, colors)):
        summaries = [ordered[model][key] for model in models]
        values = [item["mean"] for item in summaries]
        errors = np.asarray([error(item) for item in summaries]).T
        positions = x + (offset - 1) * width
        ax.bar(positions, values, width=width, color=color, label=label,
               edgecolor="black", linewidth=0.6)
        ax.errorbar(positions, values, yerr=errors, fmt="none", color="black",
                    capsize=3, linewidth=1.0)
        for position, summary in zip(positions, summaries):
            jitter = np.linspace(-0.035, 0.035, len(summary["raw_runs"]))
            ax.scatter(position + jitter, summary["raw_runs"], s=13,
                       facecolor="white", edgecolor="black", linewidth=0.55,
                       zorder=4)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_xticks(x, model_names)
    ax.set_ylabel("Paired Macro-F1 path increment")
    ax.set_title("Specified ordered adaptation path: joint holdout, $f_p=9.5$ GHz")
    ax.legend(frameon=False, ncol=3, loc="upper center")
    ax.text(0.01, 0.02,
            "Mean, 95% Student-t CI and six seeds; not an order-independent attribution.",
            transform=ax.transAxes, fontsize=8, va="bottom")
    save(fig, "fig9_cross_generator_decomposition")

    arms = ["continuous_source_fixed", "continuous_channel_adapted",
            "sparse_channel_adapted", "sparse_full_oracle",
            "permuted_continuous_source"]
    arm_names = ["Cont. fixed", "Cont. channel", "Sparse channel\n(indep. bank)",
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
    ax.set_title("Original cross-generator arms use an independent sparse-training bank")
    ax.legend(frameon=False, ncol=2, loc="upper left")
    ax.text(0.99, 0.02,
            "Original independent-bank audit; not used for paired attribution.",
            transform=ax.transAxes, fontsize=8, ha="right", va="bottom")
    save(fig, "fig10_cross_generator_arms")


if __name__ == "__main__":
    main()
