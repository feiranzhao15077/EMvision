"""Run the frozen paired-training correction on saved cross-generator data."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parents[1] / "work/tools/robustness-python"))
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import joblib
import numpy as np
from threadpoolctl import threadpool_limits

from src.robustness_diagnostics import classification_metrics
from src.robustness_generalization import fit_baseline, predict_baseline
from run_robustness_stage1 import summary, write_json

PROTOCOL = ROOT / "docs/validation/paired_training_generator_audit_protocol.json"
SOURCE = ROOT / "data/cross_generator/results.json"
OUTPUT = ROOT / "data/paired_training_generator_audit"


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    if sha(SOURCE) != protocol["source_results_sha256"]:
        raise RuntimeError("source result hash differs from frozen protocol")
    if OUTPUT.exists() and any(OUTPUT.iterdir()):
        raise FileExistsError("refusing to overwrite paired-training audit")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    condition = source["config"]["fp_ghz"].index(protocol["condition_ghz"])
    domain = protocol["domain"]
    runs = []
    with threadpool_limits(limits=1):
        for run in source["runs"]:
            seed = run["seed"]
            data_path, model_path = ROOT / run["data_file"], ROOT / run["model_file"]
            if sha(data_path) != run["data_sha256"] or sha(model_path) != run["model_sha256"]:
                raise RuntimeError("source artifact hash mismatch")
            existing = joblib.load(model_path)
            models, predictions, metrics = {}, {}, {}
            with np.load(data_path, allow_pickle=False) as data:
                train_y = data["continuous_source__y"]
                train_sparse = data["continuous_source__sparse_raw"][condition]
                test_x = data[f"test__{domain}__sparse_raw"][condition]
                test_y = data[f"test__{domain}__y"]
                for kind in protocol["models"]:
                    paired = fit_baseline(train_sparse, train_y, kind, seed, source["config"])
                    prediction = predict_baseline(paired, test_x)
                    continuous = existing[f"{kind}__continuous_channel_adapted__{condition}"]
                    continuous_prediction = predict_baseline(continuous, test_x)
                    paired_metric = classification_metrics(test_y, prediction)
                    continuous_metric = classification_metrics(test_y, continuous_prediction)
                    saved_continuous = run["metrics"][kind]["continuous_channel_adapted"][domain][condition]
                    if not np.isclose(continuous_metric["macro_f1"], saved_continuous["macro_f1"]):
                        raise RuntimeError("continuous replay mismatch")
                    metrics[kind] = dict(
                        continuous_channel_adapted=continuous_metric,
                        paired_sparse_channel_adapted=paired_metric,
                        paired_generator_gap=(paired_metric["macro_f1"]
                                              - continuous_metric["macro_f1"]),
                        independent_bank_generator_gap=(
                            run["metrics"][kind]["sparse_channel_adapted"][domain][condition]["macro_f1"]
                            - saved_continuous["macro_f1"]),
                    )
                    models[kind] = paired
                    predictions[kind] = prediction
            model_out = OUTPUT / f"seed_{seed}_models.joblib"
            pred_out = OUTPUT / f"seed_{seed}_predictions.npz"
            joblib.dump(models, model_out, compress=3)
            np.savez_compressed(pred_out, **predictions)
            runs.append(dict(seed=seed, metrics=metrics,
                             model_file=str(model_out.relative_to(ROOT)).replace("\\", "/"),
                             model_sha256=sha(model_out),
                             prediction_file=str(pred_out.relative_to(ROOT)).replace("\\", "/"),
                             prediction_sha256=sha(pred_out)))
            print("paired-training seed", seed, "done", flush=True)
    aggregate = {}
    for kind in protocol["models"]:
        aggregate[kind] = {
            key: summary([run["metrics"][kind][key] for run in runs])
            for key in ("paired_generator_gap", "independent_bank_generator_gap")
        }
        aggregate[kind]["paired_positive_count"] = sum(
            run["metrics"][kind]["paired_generator_gap"] > 0 for run in runs)
    result = dict(status="complete", protocol_sha256=sha(PROTOCOL),
                  source_results_sha256=sha(SOURCE), runs=runs, aggregate=aggregate,
                  scope=protocol["scope"])
    write_json(OUTPUT / "results.json", result)
    print(json.dumps(aggregate, indent=2), flush=True)


if __name__ == "__main__": main()
