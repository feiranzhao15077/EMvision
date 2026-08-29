"""Build the cross-generator parameter-sensitivity appendix figure."""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "data/cross_generator_sensitivity/results.json"
OUTPUT = ROOT / "docs/figures"


def main():
    result = json.loads(RESULTS.read_text(encoding="utf-8"))
    keys = list(result["protocol"]["configurations"])
    labels = ["Baseline\nN=5, σ=0.25", "Points\nN=3", "Points\nN=9",
              "Amplitude\nσ=0", "Amplitude\nσ=0.50"]
    summaries = [result["aggregate"][key]["decomposition"]["generator_gap"]
                 for key in keys]
    means = np.asarray([item["mean"] for item in summaries])
    low = means - np.asarray([item["ci95"][0] for item in summaries])
    high = np.asarray([item["ci95"][1] for item in summaries]) - means
    x = np.arange(len(keys))
    colors = ["#0072B2", "#E69F00", "#E69F00", "#009E73", "#009E73"]
    fig, ax = plt.subplots(figsize=(7.3, 4.5), constrained_layout=True)
    ax.bar(x, means, color=colors, alpha=0.8, edgecolor="black", linewidth=0.7)
    ax.errorbar(x, means, yerr=np.vstack([low, high]), fmt="none", color="black",
                linewidth=1.2, capsize=4, label="95% Student-t CI (n=6)")
    offsets = np.linspace(-0.09, 0.09, 6)
    for index, item in enumerate(summaries):
        ax.scatter(index + offsets, item["raw_runs"], s=22, facecolor="white",
                   edgecolor="black", linewidth=0.7, zorder=3)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_xticks(x, labels)
    ax.set_ylabel("Generator gap (paired Macro-F1 difference)")
    ax.set_title("Generator gap remains positive under frozen sparse-model variations")
    ax.set_ylim(-0.04, 0.52)
    ax.legend(frameon=False, loc="upper right")
    ax.text(0.01, 0.02, "MLP, joint holdout, $f_p=9.5$ GHz; simulation-only.",
            transform=ax.transAxes, fontsize=8, va="bottom")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for suffix, kwargs in ((".png", {"dpi": 400}), (".pdf", {}), (".svg", {})):
        fig.savefig(OUTPUT / ("fig11_cross_generator_sensitivity" + suffix),
                    bbox_inches="tight", facecolor="white", **kwargs)
    plt.close(fig)


if __name__ == "__main__":
    main()
