"""Compare paired and independently generated training banks."""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.cross_generator import generate_paired_generator_bank
from src.robustness_diagnostics import classification_metrics
from src.robustness_generalization import fit_baseline, predict_baseline

CFG = json.loads((ROOT / "docs/validation/cross_generator_protocol.json").read_text(encoding="utf-8"))
OUT = ROOT / "data/pairing_ablation"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "results.json"
    if path.exists():
        raise FileExistsError(f"Refusing to overwrite frozen result: {path}")
    train = CFG["train_ranges"]
    target = dict(train, **CFG["test_domains"]["joint_holdout"])
    model_cfg = {"models": {"mlp": {"hidden": 32, "lr": 0.08, "epochs": 200, "batch": 32}}}
    runs = []
    for seed in range(6):
        paired0 = generate_paired_generator_bank(200, 90000 + seed, 220000 + seed, CFG, train)
        paired1 = generate_paired_generator_bank(200, 90000 + seed, 220000 + seed, CFG, target)
        independent0 = generate_paired_generator_bank(200, 90000 + seed, 220000 + seed, CFG, train)
        independent1 = generate_paired_generator_bank(200, 95000 + seed, 225000 + seed, CFG, target)
        test = generate_paired_generator_bank(50, 110000 + seed, 240000 + seed, CFG, target)
        def score(a, b, run_seed=seed, test_bank=test):
            x = np.concatenate([a["continuous_raw"][1], b["sparse_raw"][1]])
            y = np.concatenate([a["y"], b["y"]])
            model = fit_baseline(x, y, "mlp", run_seed, model_cfg)
            return classification_metrics(test_bank["y"], predict_baseline(model, test_bank["sparse_raw"][1]))
        runs.append({"seed": seed, "paired": score(paired0, paired1), "independent": score(independent0, independent1)})
        print("pairing ablation seed", seed, flush=True)
    summary = {k: {m: {"mean": float(np.mean([r[k][m] for r in runs])), "sample_sd": float(np.std([r[k][m] for r in runs], ddof=1))} for m in ("macro_f1", "accuracy")} for k in ("paired", "independent")}
    path.write_text(json.dumps({"status": "complete", "runs": runs, "summary": summary}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("wrote", path)


if __name__ == "__main__":
    main()
