"""Run the frozen equal-budget C/G/P allocation diagnosis on locked banks."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.robustness_diagnostics import classification_metrics
from src.robustness_generalization import fit_baseline, predict_baseline

PROTOCOL = json.loads((ROOT / "docs/validation/resource_allocation_protocol.json").read_text(encoding="utf-8"))
OUT = ROOT / PROTOCOL["formal_output"]
STRATEGIES = {
    "channel_priority": [("v100", 150), ("v000", 50)],
    "generator_priority": [("v010", 150), ("v000", 50)],
    "parameter_priority": [("v001", 150), ("v000", 50)],
    "balanced_partial": [("v100", 67), ("v010", 67), ("v001", 66)],
    "all_matched_reference": [("v111", 200)],
}

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def corner(data, name):
    prefix = "p0__" if name in ("v000", "v100", "v010", "v110") else "p1__"
    channel = {"v000": 0, "v001": 0, "v010": 0, "v011": 0,
               "v100": 1, "v101": 1, "v110": 1, "v111": 1}[name]
    generator = "sparse_raw" if name in ("v010", "v011", "v110", "v111") else "continuous_raw"
    return data[prefix + generator][channel]

def take(x, y, n):
    rows = np.concatenate([np.flatnonzero(y == label)[:n] for label in np.unique(y)])
    return x[rows], y[rows]

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    output_path = OUT / "results.json"
    if output_path.exists():
        raise FileExistsError(
            f"Refusing to overwrite frozen result: {output_path}. "
            "Move it aside before rerunning the protocol."
        )
    runs = []
    for seed in PROTOCOL["seeds"]:
        path = ROOT / "data/factorial_attribution" / f"seed_{seed}.npz"
        with np.load(path, allow_pickle=False) as data:
            y = data["p0__y"]
            corners = {name: corner(data, name) for name in {n for s in STRATEGIES.values() for n, _ in s}}
            result = {"seed": seed, "source_file": str(path.relative_to(ROOT)), "source_sha256": digest(path), "strategies": {}}
            for name, parts in STRATEGIES.items():
                xs, ys = [], []
                for c, n in parts:
                    x, yy = take(corners[c], y, n)
                    xs.append(x); ys.append(yy)
                train_x, train_y = np.concatenate(xs), np.concatenate(ys)
                fitted = fit_baseline(train_x, train_y, "mlp", seed, {"models": {"mlp": {"hidden": 32, "lr": 0.08, "epochs": 200, "batch": 32}}})
                pred = predict_baseline(fitted, data["test_x"])
                metrics = classification_metrics(data["test_y"], pred)
                result["strategies"][name] = {"macro_f1": metrics["macro_f1"], "accuracy": metrics["accuracy"], "n_train": len(train_y)}
            runs.append(result)
        print("resource allocation seed", seed, flush=True)
    summary = {name: {metric: {"values": [r["strategies"][name][metric] for r in runs], "mean": float(np.mean([r["strategies"][name][metric] for r in runs]))} for metric in ("macro_f1", "accuracy")} for name in STRATEGIES}
    payload = {"status": "complete", "protocol": PROTOCOL, "runs": runs, "summary": summary}
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print("wrote", output_path)

if __name__ == "__main__":
    main()
