"""Compute paired frozen-evaluation and retraining attribution tables."""
import hashlib
import json
import sys
from pathlib import Path

import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.cross_generator import generate_paired_generator_bank
from src.robustness_diagnostics import classification_metrics
from src.robustness_generalization import predict_baseline

MASTER = json.loads((ROOT / "docs/validation/simulation_only_master_protocol_v2.json").read_text(encoding="utf-8"))
CFG = json.loads((ROOT / "docs/validation/cross_generator_protocol.json").read_text(encoding="utf-8"))
FACT = json.loads((ROOT / "docs/validation/factorial_attribution_protocol.json").read_text(encoding="utf-8"))
OUT = ROOT / MASTER["formal_output"]
CORNERS = ("v000", "v100", "v010", "v110", "v001", "v101", "v011", "v111")
PATHS = (("C", "G", "P"), ("C", "P", "G"), ("G", "C", "P"),
         ("G", "P", "C"), ("P", "C", "G"), ("P", "G", "C"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def corners(bank0, bank1):
    return {"v000": bank0["continuous_raw"][0], "v100": bank0["continuous_raw"][1],
            "v010": bank0["sparse_raw"][0], "v110": bank0["sparse_raw"][1],
            "v001": bank1["continuous_raw"][0], "v101": bank1["continuous_raw"][1],
            "v011": bank1["sparse_raw"][0], "v111": bank1["sparse_raw"][1]}


def derive(values):
    collected = {f: [] for f in "CGP"}
    paths = {}
    for path in PATHS:
        state = [0, 0, 0]
        steps = {}
        for factor in path:
            i = "CGP".index(factor)
            before = "v" + "".join(map(str, state))
            state[i] = 1
            after = "v" + "".join(map(str, state))
            steps[factor] = float(values[after] - values[before])
            collected[factor].append(steps[factor])
        paths["".join(path)] = steps
    shapley = {f: float(np.mean(collected[f])) for f in "CGP"}
    return {"values": values, "paths": paths, "shapley": shapley,
            "total_gain": float(values["v111"] - values["v000"]),
            "efficiency_residual": float(sum(shapley.values()) - (values["v111"] - values["v000"]))}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    output = OUT / "results.json"
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite frozen result: {output}")
    source = json.loads((ROOT / "data/factorial_attribution/results.json").read_text(encoding="utf-8"))
    runs = []
    train_ranges = CFG["train_ranges"]
    target_ranges = dict(train_ranges, **CFG["test_domains"]["joint_holdout"])
    for seed in MASTER["seeds"]:
        locked = next(r for r in source["runs"] if r["seed"] == seed)
        data_path = ROOT / locked["data_file"]
        model_path = ROOT / locked["model_file"]
        if sha(data_path) != locked["data_sha256"] or sha(model_path) != locked["model_sha256"]:
            raise RuntimeError(f"locked artifact hash mismatch for seed {seed}")
        with np.load(data_path, allow_pickle=False) as data:
            locked_test = data["test_x"].copy()
            locked_y = data["test_y"].copy()
        test0 = generate_paired_generator_bank(50, 110000 + seed, 240000 + seed, CFG, train_ranges)
        test1 = generate_paired_generator_bank(50, 110000 + seed, 240000 + seed, CFG, target_ranges)
        test_corners = corners(test0, test1)
        if not np.array_equal(test1["y"], locked_y) or not np.allclose(test1["sparse_raw"][1], locked_test, atol=0.0, rtol=0.0):
            raise RuntimeError(f"v111 test replay mismatch for seed {seed}")
        models = joblib.load(model_path)
        frozen = models["v000"]
        eval_values = {name: classification_metrics(test1["y"], predict_baseline(frozen, test_corners[name]))["macro_f1"] for name in CORNERS}
        retrain_values = {name: locked["metrics"][name]["macro_f1"] for name in CORNERS}
        runs.append({"seed": seed, "evaluation": derive(eval_values), "retraining": derive(retrain_values)})
        print("dual estimand seed", seed, flush=True)
    summary = {}
    for kind in ("evaluation", "retraining"):
        summary[kind] = {"shapley_mean": {f: float(np.mean([r[kind]["shapley"][f] for r in runs])) for f in "CGP"},
                         "total_gain_mean": float(np.mean([r[kind]["total_gain"] for r in runs]))}
    payload = {"status": "complete", "protocol": MASTER, "runs": runs, "summary": summary}
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("wrote", output)


if __name__ == "__main__":
    main()
