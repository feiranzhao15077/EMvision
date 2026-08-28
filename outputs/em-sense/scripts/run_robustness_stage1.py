"""Run the frozen stage-one diagnosis; never overwrite the v6 data files."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.experiment_protocol import metadata, sample_sd, mean_ci95
from src.robustness_diagnostics import (
    FEATURE_NAMES, LATENT_NAMES, channel_gains, classification_metrics,
    fit_frozen, generate_bank,
)

PROTOCOL = ROOT / "docs/validation/robustness_stage1_protocol.json"
SOURCES = [Path(__file__), ROOT / "src/robustness_diagnostics.py",
           ROOT / "src/recognition.py", ROOT / "src/recognition_data.py",
           ROOT / "src/micro_doppler.py", ROOT / "src/sheath_microdoppler.py",
           ROOT / "src/experiment_protocol.py", ROOT / "src/fdtd_plasma.py",
           ROOT / "src/constants.py"]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2,
                                    allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def summary(values):
    values = [float(v) for v in values]
    mean, sd = float(np.mean(values)), sample_sd(values)
    return dict(raw_runs=values, mean=mean, sample_sd=sd,
                ci95=mean_ci95(mean, sd, len(values)))


def aggregate(runs, config):
    arms, nc = config["arms"], len(config["fp_ghz"])
    out = {a: {metric: [summary([r["metrics"][a][ci][metric] for r in runs])
                       for ci in range(nc)]
               for metric in ("accuracy", "macro_f1")} for a in arms}
    contrasts = {}
    for arm in ("fixed_shape", "fixed_rms", "fixed_augmented"):
        contrasts[arm] = {}
        for metric in ("accuracy", "macro_f1"):
            differences = [[r["metrics"][arm][ci][metric]
                            - r["metrics"]["fixed_raw"][ci][metric]
                            for ci in range(nc)] for r in runs]
            contrasts[arm][metric] = dict(
                by_condition=[summary([d[ci] for d in differences]) for ci in range(nc)],
                equal_condition_mean=summary([np.mean(d) for d in differences]))
    controls = {}
    for control in ("noise_metrics", "scaled_metrics"):
        controls[control] = {}
        for arm in runs[0][control]:
            if control == "noise_metrics":
                controls[control][arm] = {m: summary([r[control][arm][m] for r in runs])
                                         for m in ("accuracy", "macro_f1")}
            else:
                controls[control][arm] = {m: [summary([r[control][arm][ci][m] for r in runs])
                                              for ci in range(nc)]
                                         for m in ("accuracy", "macro_f1")}
    return dict(by_arm=out, paired_contrasts=contrasts, controls=controls,
                primary=contrasts["fixed_rms"]["macro_f1"]["equal_condition_mean"])


def run_seed(seed, config, directory):
    start = time.perf_counter()
    print(f"seed {seed}: generating paired training records", flush=True)
    train = generate_bank(config["n_train_per_class"], config["train_seed_offset"] + seed,
                          config, config["augmentation_seed_offset"] + seed)
    print(f"seed {seed}: generating fresh test records", flush=True)
    test = generate_bank(config["n_test_per_class"], config["test_seed_offset"] + seed,
                         config, include_scaled=True)
    arrays = {"train_" + k: v for k, v in train.items()}
    arrays.update({"test_" + k: v for k, v in test.items()})
    models = {}
    mlp, y = config["mlp"], train["y"]
    models["fixed_raw"] = fit_frozen(train["raw"][0], y, seed, mlp)
    models["fixed_shape"] = fit_frozen(train["raw"][0], y, seed, mlp,
                                      config["retained_shape_features"])
    models["fixed_rms"] = fit_frozen(train["rms"][0], y, seed, mlp)
    models["fixed_augmented"] = fit_frozen(train["aug_raw"], y, seed, mlp)
    result = dict(seed=seed, metrics={}, scaled_metrics={}, noise_metrics={},
                  fingerprints={}, elapsed_s=None)
    for arm in config["arms"]:
        result["metrics"][arm] = []
        predictions = []
        scaled_predictions = []
        if arm != "per_condition":
            result["scaled_metrics"][arm] = []
        for ci in range(len(config["fp_ghz"])):
            model = (fit_frozen(train["raw"][ci], y, seed, mlp)
                     if arm == "per_condition" else models[arm])
            fingerprint = model.digest()
            features = "rms" if arm == "fixed_rms" else "raw"
            prediction = model.predict(test[features][ci])
            predictions.append(prediction)
            result["metrics"][arm].append(classification_metrics(test["y"], prediction))
            if arm != "per_condition":
                scaled = model.predict(test["scaled_" + features][ci])
                scaled_predictions.append(scaled)
                result["scaled_metrics"][arm].append(classification_metrics(test["y"], scaled))
            if model.digest() != fingerprint:
                raise RuntimeError("model or training statistics mutated during prediction")
            model_id = arm + (f"_{ci}" if arm == "per_condition" else "")
            result["fingerprints"][model_id] = fingerprint
            arrays.update({f"model_{model_id}_{k}": v for k, v in model.arrays().items()})
        arrays["pred_" + arm] = np.asarray(predictions)
        if scaled_predictions:
            arrays["scaled_pred_" + arm] = np.asarray(scaled_predictions)

    # Augmented pure-noise records equal raw pure-noise records exactly.
    for arm in config["arms"]:
        feature = "noise_rms" if arm == "fixed_rms" else "noise_raw"
        columns = config["retained_shape_features"] if arm == "fixed_shape" else None
        model = fit_frozen(train[feature], y, seed, mlp, columns)
        before = model.digest()
        prediction = model.predict(test[feature])
        assert before == model.digest()
        result["noise_metrics"][arm] = classification_metrics(test["y"], prediction)
        arrays["noise_pred_" + arm] = prediction
        arrays.update({f"noise_model_{arm}_{k}": v for k, v in model.arrays().items()})
    for features in ("raw", "rms"):
        mu = train[features][0].mean(axis=0)
        sd = train[features][0].std(axis=0) + 1e-12
        arrays[f"test_{features}_mean_shift_training_sd"] = (
            test[features].mean(axis=1) - mu) / sd
    result["scaled_rms_feature_max_abs_difference"] = float(np.max(
        np.abs(test["scaled_rms"] - test["rms"][0][None, :, :])))
    if not np.allclose(test["scaled_rms"], test["rms"][0][None, :, :],
                       atol=1e-9, rtol=1e-9):
        raise RuntimeError("RMS features failed whole-observation scale invariance")
    path = directory / f"seed_{seed}.npz"
    np.savez_compressed(path, **arrays)
    result.update(data_file=str(path.relative_to(ROOT)).replace("\\", "/"),
                  data_sha256=sha(path), elapsed_s=time.perf_counter() - start)
    print(f"seed {seed}: done in {result['elapsed_s']:.1f}s; fp=9.5 accuracies "
          + str({a: result["metrics"][a][3]["accuracy"] for a in config["arms"]}), flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    config = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    if args.smoke:
        config.update(n_train_per_class=4, n_test_per_class=2, seeds=[0, 1])
        config["mlp"]["epochs"] = 2
    directory = ROOT / ("docs/validation/robustness_stage1_smoke" if args.smoke
                        else "data/robustness_stage1")
    directory.mkdir(parents=True, exist_ok=True)
    if (directory / "results.json").exists():
        raise FileExistsError("results already exist; preserve them, do not silently overwrite")
    result = dict(status="running", mode="smoke" if args.smoke else "frozen_full",
                  started_utc=datetime.now(timezone.utc).isoformat(), config=config,
                  protocol_sha256=sha(PROTOCOL),
                  source_sha256={str(p.relative_to(ROOT)).replace("\\", "/"): sha(p) for p in SOURCES},
                  environment=dict(python=platform.python_version(), numpy=np.__version__,
                                   platform=platform.platform()),
                  feature_names=FEATURE_NAMES, latent_names=LATENT_NAMES,
                  receiver_protocol=metadata(), runs=[])
    result["receiver_protocol"].update(split="independent generation; paired conditions",
                                        training="five explicitly named arms")
    gains = channel_gains(config)
    result["attenuation_db"] = (-20 * np.log10(np.abs(gains))).tolist()
    try:
        for seed in config["seeds"]:
            result["runs"].append(run_seed(seed, config, directory))
            write_json(directory / "progress.json", result)
        result.update(aggregate(result["runs"], config))
        result.update(status="complete", completed_utc=datetime.now(timezone.utc).isoformat())
        write_json(directory / "results.json", result)
        print("PRIMARY paired macro-F1:", result["primary"], flush=True)
    except Exception as error:
        result.update(status="failed", error=f"{type(error).__name__}: {error}")
        write_json(directory / "failure.json", result)
        raise


if __name__ == "__main__":
    main()
