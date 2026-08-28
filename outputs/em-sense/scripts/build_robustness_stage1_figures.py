"""Plot stage-one results only after independent replay verification passes."""
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".mplcache"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from verify_robustness_stage1 import verify

LABELS = {
    "fixed_raw": "Fixed: raw features",
    "fixed_shape": "Fixed: drop amplitude features",
    "fixed_rms": "Fixed: observed RMS normalization",
    "fixed_augmented": "Fixed: attenuation augmentation",
    "per_condition": "Retrained for each condition",
}
COLORS = ["#333333", "#0072B2", "#D55E00", "#009E73", "#CC79A7"]


def main():
    path = ROOT / "data/robustness_stage1/results.json"
    verification = verify(path)
    if verification["failures"]:
        raise RuntimeError(verification["failures"])
    data = json.loads(path.read_text(encoding="utf-8"))
    if data["mode"] != "frozen_full":
        raise ValueError("smoke data must not be used for paper figures")
    output = ROOT / "paper_figures/robustness_stage1"
    output.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                         "svg.fonttype": "none", "pdf.fonttype": 42})
    files = []

    def save(fig, name):
        for extension in ("png", "svg", "pdf"):
            target = output / (name + "." + extension)
            fig.savefig(target, dpi=180, bbox_inches="tight")
            files.append(target)
        plt.close(fig)

    arms, attenuation = data["config"]["arms"], data["attenuation_db"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    for arm, color, marker in zip(arms, COLORS, ["o", "s", "^", "D", "v"]):
        for ax, metric in zip(axes, ["accuracy", "macro_f1"]):
            values = data["by_arm"][arm][metric]
            ax.errorbar(attenuation, [100*v["mean"] for v in values],
                        yerr=[100*v["sample_sd"] for v in values],
                        label=LABELS[arm], color=color, marker=marker,
                        linewidth=1.5, markersize=4, capsize=2)
    for ax, title in zip(axes, ["(a) Accuracy", "(b) Macro-F1"]):
        ax.axvspan(0, 20, color="#009E73", alpha=.07)
        ax.axvline(20, color="#009E73", linewidth=.8, linestyle=":")
        ax.set(xlabel="Round-trip attenuation (dB)", ylabel="Score (%)",
               title=title, ylim=(0, 105), xlim=(-1, 63))
        ax.grid(alpha=.18)
    axes[0].axhline(100/3, color="gray", linewidth=.8, linestyle="--")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=2,
               bbox_to_anchor=(.5, -.04), fontsize=9)
    fig.suptitle("Synthetic paired tests: six runs, mean ± sample SD\n"
                 "Green band: augmentation training support (0–20 dB)", fontsize=11)
    fig.tight_layout(rect=(0, .13, 1, .91))
    save(fig, "stage1_performance")

    fig, ax = plt.subplots(figsize=(8, 3.6))
    selected = ["fixed_shape", "fixed_rms", "fixed_augmented"]
    for i, arm in enumerate(selected):
        result = data["paired_contrasts"][arm]["macro_f1"]["equal_condition_mean"]
        mean = 100 * result["mean"]
        low, high = np.asarray(result["ci95"]) * 100
        ax.errorbar(mean, i, xerr=[[mean-low], [high-mean]], fmt="o",
                    color=COLORS[arms.index(arm)], capsize=4)
    ax.set_yticks(range(3), [LABELS[a] for a in selected])
    ax.invert_yaxis()
    ax.axvline(0, color="black", linestyle="--", linewidth=.8)
    ax.set(xlabel="Paired macro-F1 difference vs fixed raw (percentage points)",
           title="Equal weighting of all six conditions; 95% Student-t intervals\n"
                 "RMS comparison prespecified as primary; others exploratory")
    ax.grid(axis="x", alpha=.2)
    fig.tight_layout()
    save(fig, "stage1_paired_differences")

    ci = data["config"]["fp_ghz"].index(9.5)
    fig, axes = plt.subplots(2, 3, figsize=(10.5, 6.5))
    for ax, arm in zip(axes.flat, arms):
        cm = sum(np.asarray(r["metrics"][arm][ci]["confusion_matrix"]) for r in data["runs"])
        fraction = cm / cm.sum(axis=1, keepdims=True)
        ax.imshow(fraction, vmin=0, vmax=1, cmap="Blues")
        for row in range(3):
            for col in range(3):
                ax.text(col, row, f"{cm[row, col]}\n{100*fraction[row, col]:.1f}%",
                        ha="center", va="center", fontsize=9,
                        color="white" if fraction[row, col] > .55 else "black")
        ax.set(xticks=range(3), xticklabels=[2, 3, 4], yticks=range(3), yticklabels=[2, 3, 4],
               xlabel="Predicted blades", ylabel="True blades", title=LABELS[arm])
        ax.title.set_fontsize(9)
    axes[1, 2].axis("off")
    axes[1, 2].text(.02, .8, "fp = 9.5 GHz\nAttenuation ≈ 18.2 dB\n\nCounts pooled over six test runs.\nRows normalized for color only.\nThese are synthetic records,\nnot measured radar data.", fontsize=11, va="top")
    fig.tight_layout()
    save(fig, "stage1_confusion")

    with np.load(ROOT / data["runs"][0]["data_file"], allow_pickle=False) as z:
        indices = [0, 3, 4]
        fig, axes = plt.subplots(1, 3, figsize=(11, 3.8))
        for ax, feature, index, title in zip(
                axes, ["raw", "rms", "rms"], [2, 2, 5],
                ["Raw envelope mean", "RMS-normalized envelope mean", "RMS-normalized spectral entropy"]):
            ax.boxplot([z["test_" + feature][i, :, index] for i in indices],
                       tick_labels=["0", "9.5", "12"], showfliers=False)
            ax.set(xlabel="fp (GHz)", title=title)
            ax.title.set_fontsize(10)
            ax.grid(axis="y", alpha=.2)
        fig.suptitle("Feature distributions: representative seed 0, 150 paired test records\n"
                     "Boxes: quartiles; whiskers: 1.5 IQR; outlier markers omitted", fontsize=10)
        fig.tight_layout(rect=(0, 0, 1, .86))
        save(fig, "stage1_feature_distributions")
    manifest = dict(results_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                    script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                    matplotlib=matplotlib.__version__, verification=verification,
                    files={str(p.relative_to(ROOT)).replace("\\", "/"): hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {len(files)} figures and manifest to {output}")


if __name__ == "__main__":
    main()
