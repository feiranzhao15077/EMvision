"""Run leave-one-generator-out tests within the analytical generator family."""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.cross_generator import generate_paired_generator_bank
from src.robustness_diagnostics import classification_metrics
from src.robustness_generalization import fit_baseline, predict_baseline
from src.third_generator import generate_paired_third_bank

PROTO = json.loads((ROOT / "docs/validation/leave_one_generator_protocol.json").read_text(encoding="utf-8"))
CFG = json.loads((ROOT / "docs/validation/cross_generator_protocol.json").read_text(encoding="utf-8"))
OUT = ROOT / PROTO["formal_output"]
GENS = ("continuous", "sparse", "segmented")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    output = OUT / "results.json"
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite frozen result: {output}")
    train_ranges = CFG["train_ranges"]
    target_ranges = dict(train_ranges, **CFG["test_domains"]["joint_holdout"])
    runs = []
    model_cfg = {"models": {"mlp": {"hidden": 32, "lr": 0.08, "epochs": 200, "batch": 32}}}
    for seed in PROTO["seeds"]:
        source = generate_paired_generator_bank(200, 90000 + seed, 220000 + seed, CFG, train_ranges)
        target = generate_paired_generator_bank(50, 110000 + seed, 240000 + seed, CFG, target_ranges)
        third_source = generate_paired_third_bank(200, 90000 + seed, 220000 + seed, CFG, train_ranges)
        third_target = generate_paired_third_bank(50, 110000 + seed, 240000 + seed, CFG, target_ranges)
        banks = {"continuous": source["continuous_raw"][1], "sparse": source["sparse_raw"][1],
                 "segmented": third_source["segmented_raw"][1]}
        tests = {"continuous": target["continuous_raw"][1], "sparse": target["sparse_raw"][1],
                 "segmented": third_target["segmented_raw"][1]}
        y = source["y"]
        yt = target["y"]
        result = {"seed": seed, "held_out": {}}
        for held in GENS:
            train_names = [name for name in GENS if name != held]
            x_train = np.concatenate([banks[name] for name in train_names])
            y_train = np.concatenate([y, y])
            fitted = fit_baseline(x_train, y_train, "mlp", seed, model_cfg)
            result["held_out"][held] = classification_metrics(yt, predict_baseline(fitted, tests[held]))
        runs.append(result)
        print("leave-one-generator seed", seed, flush=True)
    summary = {held: {metric: float(np.mean([r["held_out"][held][metric] for r in runs]))
                      for metric in ("macro_f1", "accuracy")} for held in GENS}
    output.write_text(json.dumps({"status": "complete", "protocol": PROTO,
                                  "runs": runs, "summary": summary}, ensure_ascii=False, indent=2) + "\n",
                                 encoding="utf-8")
    print("wrote", output)


if __name__ == "__main__":
    main()
