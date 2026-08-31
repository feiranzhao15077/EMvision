"""Build a supplementary figure from the frozen third-generator results."""
import json
from pathlib import Path
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "data/third_generator/results.json"
OUT = ROOT / "docs/figures/fig13_third_generator_stress"
NAMES = ["segmented_source_fixed", "segmented_channel_adapted", "segmented_full_match", "sparse_target_reference"]
LABELS = ["Segmented\nsource", "Segmented\nchannel", "Segmented\nfull match", "Sparse\ntarget ref."]
COLORS = ["#4C78A8", "#E69F00", "#CC6677", "#009E73"]
mpl.rcParams.update({"font.family": "sans-serif", "font.size": 8, "axes.spines.top": False,
                     "axes.spines.right": False, "pdf.fonttype": 42, "svg.fonttype": "none"})

def main():
    data = json.loads(RESULTS.read_text(encoding="utf-8"))
    if data.get("status") != "complete" or len(data.get("runs", [])) != 6:
        raise RuntimeError("third-generator results are incomplete")
    values = np.array([[r["metrics"][n]["macro_f1"] for n in NAMES] for r in data["runs"]])
    means = values.mean(0)
    sd = values.std(0, ddof=1)
    fig, ax = plt.subplots(figsize=(6.6, 3.8), constrained_layout=True)
    x = np.arange(len(NAMES))
    ax.bar(x, means, color=COLORS, edgecolor="black", linewidth=.6, width=.62, zorder=1)
    ax.errorbar(x, means, yerr=2.571 * sd / np.sqrt(6), fmt="none", color="black", capsize=3, linewidth=1, zorder=3)
    for i in range(values.shape[0]):
        ax.scatter(x + np.linspace(-.16, .16, 6)[i], values[i], s=20, facecolor="white", edgecolor="black", linewidth=.55, zorder=4)
    for xi, yi in zip(x, means):
        ax.text(xi, yi + .035, f"{yi:.3f}", ha="center", fontsize=8)
    ax.axhline(1/3, color="#666666", linestyle="--", linewidth=.8, label="three-class chance accuracy (reference)")
    ax.set_xticks(x, LABELS)
    ax.set_ylabel("Macro-F1 on fixed sparse target")
    ax.set_ylim(0, 1.12)
    ax.set_title("Third-generator paired stress test", loc="left", fontweight="bold")
    ax.text(.01, .98, "n=6 seeds; points are seed values; bars show mean ± 95% Student-t CI", transform=ax.transAxes, va="top", fontsize=7)
    ax.legend(frameon=False, fontsize=7, loc="upper right")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    for ext, kwargs in (("png", {"dpi": 600}), ("pdf", {}), ("svg", {})):
        fig.savefig(OUT.with_suffix("." + ext), facecolor="white", bbox_inches="tight", **kwargs)
    plt.close(fig)

if __name__ == "__main__":
    main()
