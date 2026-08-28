"""Frozen classifier/parameter holdout experiment; local synthetic models only."""
import argparse
from datetime import datetime, timezone
import importlib.metadata
import json
from pathlib import Path
import platform
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
DEPENDENCIES = ROOT.parents[1] / "work/tools/robustness-python"
sys.path.insert(0, str(DEPENDENCIES))
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import joblib
import numpy as np
import scipy
from threadpoolctl import threadpool_limits
from src.robustness_diagnostics import classification_metrics, channel_gains
from src.robustness_generalization import generate_domain_bank, fit_baseline, predict_baseline
from run_robustness_stage1 import summary, sha, write_json, SOURCES as STAGE1_SOURCES

PROTOCOL = ROOT / "docs/validation/robustness_stage2_protocol.json"
SOURCES = STAGE1_SOURCES + [Path(__file__), ROOT / "src/robustness_generalization.py"]


def aggregate(runs, config):
    result, contrasts, controls = {}, {}, {}
    domains, nc = list(config["test_domains"]), len(config["fp_ghz"])
    for kind in config["models"]:
        result[kind], contrasts[kind], controls[kind] = {}, {}, {}
        for arm in config["arms"]:
            result[kind][arm] = {domain: {metric: [summary([
                r["metrics"][kind][arm][domain][ci][metric] for r in runs]) for ci in range(nc)]
                for metric in ("accuracy", "macro_f1")} for domain in domains}
            controls[kind][arm] = {metric: summary([r["noise_metrics"][kind][arm][metric] for r in runs])
                                   for metric in ("accuracy", "macro_f1")}
            if arm != "fixed_raw":
                contrasts[kind][arm] = {}
                for metric in ("accuracy", "macro_f1"):
                    differences = np.asarray([[[r["metrics"][kind][arm][domain][ci][metric]
                                               - r["metrics"][kind]["fixed_raw"][domain][ci][metric]
                                               for ci in range(nc)] for domain in domains] for r in runs])
                    contrasts[kind][arm][metric] = dict(
                        by_domain={domain: [summary(differences[:, di, ci]) for ci in range(nc)]
                                   for di, domain in enumerate(domains)},
                        heldout_supported=summary(differences[:, 1:, :4].mean(axis=(1, 2))))
    return dict(by_model=result, paired_contrasts=contrasts, controls=controls,
                primary=contrasts["mlp"]["fixed_augmented"]["macro_f1"]["heldout_supported"])


def run_seed(seed, config, directory):
    start = time.perf_counter()
    print(f"stage2 seed {seed}: training bank", flush=True)
    train = generate_domain_bank(config["n_train_per_class"], config["train_seed_offset"]+seed,
                                 config, config["train_ranges"], config["augmentation_seed_offset"]+seed)
    tests = {}
    for name, override in config["test_domains"].items():
        print(f"stage2 seed {seed}: test domain {name}", flush=True)
        ranges = dict(config["train_ranges"], **override)
        tests[name] = generate_domain_bank(config["n_test_per_class"], config["test_seed_offset"]+seed,
                                          config, ranges)
    arrays = {"train__"+k: v for k, v in train.items()}
    for domain, bank in tests.items():
        arrays.update({f"test__{domain}__{k}": v for k, v in bank.items()})
    models, result = {}, dict(seed=seed, metrics={}, noise_metrics={})
    for kind in config["models"]:
        result["metrics"][kind], result["noise_metrics"][kind] = {}, {}
        for arm in config["arms"]:
            cols = config["retained_shape_features"] if arm == "fixed_shape" else None
            feature = "rms" if arm == "fixed_rms" else "raw"
            x = train["aug_raw"] if arm == "fixed_augmented" else train[feature][0]
            fitted = fit_baseline(x, train["y"], kind, seed, config, cols)
            model_id = kind + "__" + arm
            models[model_id] = fitted
            fingerprint = joblib.hash(fitted)
            result["metrics"][kind][arm] = {}
            for domain, bank in tests.items():
                predictions = [predict_baseline(fitted, x) for x in bank[feature]]
                arrays[f"pred__{model_id}__{domain}"] = np.asarray(predictions)
                result["metrics"][kind][arm][domain] = [classification_metrics(bank["y"], p) for p in predictions]
            if joblib.hash(fitted) != fingerprint:
                raise RuntimeError("prediction mutated model: " + model_id)
            noise_arm = "fixed_raw" if arm == "fixed_augmented" else arm
            noise_id = "noise__" + kind + "__" + noise_arm
            if noise_id not in models:
                models[noise_id] = fit_baseline(train["noise_"+feature], train["y"], kind, seed, config, cols)
            p = predict_baseline(models[noise_id], tests["in_distribution"]["noise_"+feature])
            arrays["noise_pred__" + model_id] = p
            result["noise_metrics"][kind][arm] = classification_metrics(tests["in_distribution"]["y"], p)
    path = directory / f"seed_{seed}.npz"
    model_path = directory / f"seed_{seed}_models.joblib"
    np.savez_compressed(path, **arrays)
    joblib.dump(models, model_path, compress=3)
    result.update(data_file=str(path.relative_to(ROOT)).replace("\\", "/"), data_sha256=sha(path),
                  model_file=str(model_path.relative_to(ROOT)).replace("\\", "/"), model_sha256=sha(model_path),
                  elapsed_s=time.perf_counter()-start)
    print(f"stage2 seed {seed}: done in {result['elapsed_s']:.1f}s", flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    config = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    versions = {name: importlib.metadata.version(name) for name in config["required_versions"]}
    if versions != config["required_versions"]:
        raise RuntimeError("dependency versions differ from frozen protocol: " + str(versions))
    if args.smoke:
        config.update(seeds=[0, 1], n_train_per_class=4, n_test_per_class=2)
        config["models"]["mlp"]["epochs"] = 2
        config["models"]["rf"]["n_estimators"] = 3
    relative = args.output or Path("docs/validation/robustness_stage2_smoke" if args.smoke else "data/robustness_stage2")
    directory = (ROOT / relative).resolve()
    directory.relative_to(ROOT)
    if directory.exists() and any(directory.iterdir()):
        raise FileExistsError("refusing to overwrite any existing experiment files")
    directory.mkdir(parents=True, exist_ok=True)
    result = dict(status="running", mode="smoke" if args.smoke else "frozen_full", config=config,
                  started_utc=datetime.now(timezone.utc).isoformat(), protocol_sha256=sha(PROTOCOL),
                  source_sha256={str(p.relative_to(ROOT)).replace("\\", "/"): sha(p) for p in SOURCES},
                  environment=dict(python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
                                   dependencies=versions, thread_limit=1),
                  attenuation_db=(-20*np.log10(np.abs(channel_gains(config)))).tolist(), runs=[])
    try:
        with threadpool_limits(limits=1):
            for seed in config["seeds"]:
                result["runs"].append(run_seed(seed, config, directory))
                write_json(directory / "progress.json", result)
        result.update(aggregate(result["runs"], config), status="complete",
                      completed_utc=datetime.now(timezone.utc).isoformat())
        write_json(directory / "results.json", result)
        print("PRIMARY stage2", result["primary"], flush=True)
    except Exception as error:
        result.update(status="failed", error=f"{type(error).__name__}: {error}")
        write_json(directory / "failure.json", result)
        raise


if __name__ == "__main__":
    main()
