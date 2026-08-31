"""Evaluate feature-family sensitivity on the locked factorial test banks."""
import json
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.robustness_generalization import fit_baseline, predict_baseline
from src.robustness_diagnostics import classification_metrics

OUT = ROOT / "data/feature_group_ablation"
GROUPS = {"micro_doppler": [0, 1], "amplitude_shape": [2, 3, 4, 5, 6], "joint": list(range(7))}
CORNERS = ("v000", "v100", "v010", "v110", "v001", "v101", "v011", "v111")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "results.json"
    if path.exists():
        raise FileExistsError(f"Refusing to overwrite frozen result: {path}")
    cfg = json.loads((ROOT / "docs/validation/cross_generator_protocol.json").read_text(encoding="utf-8"))
    model_cfg = {"models": {"mlp": {"hidden": 32, "lr": 0.08, "epochs": 200, "batch": 32}}}
    runs = []
    for seed in range(6):
        with np.load(ROOT / "data/factorial_attribution" / f"seed_{seed}.npz", allow_pickle=False) as d:
            corners = {"v000": d["p0__continuous_raw"][0], "v100": d["p0__continuous_raw"][1], "v010": d["p0__sparse_raw"][0], "v110": d["p0__sparse_raw"][1], "v001": d["p1__continuous_raw"][0], "v101": d["p1__continuous_raw"][1], "v011": d["p1__sparse_raw"][0], "v111": d["p1__sparse_raw"][1]}
            y, test_x, test_y = d["p0__y"], d["test_x"], d["test_y"]
        result = {"seed": seed, "groups": {}}
        for group, cols in GROUPS.items():
            result["groups"][group] = {}
            for corner in CORNERS:
                fitted = fit_baseline(corners[corner][:, cols], y, "mlp", seed, model_cfg)
                result["groups"][group][corner] = classification_metrics(test_y, predict_baseline(fitted, test_x[:, cols]))
        runs.append(result)
        print("feature group seed", seed, flush=True)
    summary = {g: {c: {m: float(np.mean([r["groups"][g][c][m] for r in runs])) for m in ("macro_f1", "accuracy")} for c in CORNERS} for g in GROUPS}
    path.write_text(json.dumps({"status": "complete", "groups": GROUPS, "runs": runs, "summary": summary}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("wrote", path)


if __name__ == "__main__":
    main()
