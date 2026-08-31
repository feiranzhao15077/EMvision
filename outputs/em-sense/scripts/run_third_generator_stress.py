"""Run the frozen third-generator paired stress test."""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.robustness_diagnostics import classification_metrics
from src.robustness_generalization import fit_baseline, predict_baseline
from src.third_generator import generate_paired_third_bank

PROTO = json.loads((ROOT / "docs/validation/third_generator_protocol.json").read_text(encoding="utf-8"))
CFG = json.loads((ROOT / "docs/validation/cross_generator_protocol.json").read_text(encoding="utf-8"))
OUT = ROOT / PROTO["formal_output"]
SOURCE = CFG["train_ranges"]
TARGET = CFG["test_domains"]["joint_holdout"]

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    output_path = OUT / "results.json"
    if output_path.exists():
        raise FileExistsError(
            f"Refusing to overwrite frozen result: {output_path}. "
            "Move it aside before rerunning the protocol."
        )
    runs = []
    for seed in PROTO["seeds"]:
        source = generate_paired_third_bank(200, 70000 + seed, 71000 + seed, CFG, SOURCE)
        target = generate_paired_third_bank(200, 70000 + seed, 71000 + seed, CFG, TARGET)
        test = target["sparse_raw"][1]
        ytest = target["y"]
        if not np.array_equal(source["y"], target["y"]):
            raise RuntimeError("paired source/target labels diverged")
        np.testing.assert_allclose(source["noise"], target["noise"])
        if not np.allclose(source["latent"][:, 4:], target["latent"][:, 4:], atol=0.0, rtol=0.0):
            raise RuntimeError("paired source/target nuisance latents diverged")
        arms = {
            "segmented_source_fixed": (source["segmented_raw"][0], source["y"]),
            "segmented_channel_adapted": (source["segmented_raw"][1], source["y"]),
            "segmented_full_match": (target["segmented_raw"][1], target["y"]),
            "sparse_target_reference": (target["sparse_raw"][1], target["y"]),
        }
        metrics = {}
        model_cfg = {"models": {"mlp": {"hidden": 32, "lr": 0.08, "epochs": 200, "batch": 32}}}
        for name, (x, y) in arms.items():
            fitted = fit_baseline(x, y, "mlp", seed, model_cfg)
            metrics[name] = classification_metrics(ytest, predict_baseline(fitted, test))
        runs.append({"seed": seed, "metrics": metrics})
        print("third generator seed", seed, flush=True)
    summary = {}
    for name in runs[0]["metrics"]:
        summary[name] = {m: float(np.mean([r["metrics"][name][m] for r in runs])) for m in ("macro_f1", "accuracy")}
    output_path.write_text(json.dumps({"status": "complete", "protocol": PROTO, "runs": runs, "summary": summary}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("wrote", output_path)

if __name__ == "__main__":
    main()
