"""Run the frozen adaptation-gap decomposition on local synthetic data."""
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
from src.robustness_generalization import (
    fit_baseline,
    generate_domain_bank,
    predict_baseline,
)
from run_robustness_stage1 import sha, summary, write_json


PROTOCOL = ROOT / "docs/validation/adaptation_gap_protocol.json"
SOURCES = [
    Path(__file__),
    ROOT / "src/robustness_generalization.py",
    ROOT / "src/robustness_diagnostics.py",
    ROOT / "src/recognition.py",
    ROOT / "src/recognition_data.py",
    ROOT / "src/micro_doppler.py",
    ROOT / "src/sheath_microdoppler.py",
    ROOT / "src/experiment_protocol.py",
    ROOT / "src/fdtd_plasma.py",
    ROOT / "src/constants.py",
]


def conservative_baseline(run, kind, domain, condition, config):
    return max(
        float(config["chance_macro_f1"]),
        run["noise_metrics"][kind][domain]["macro_f1"],
        run["metrics"][kind]["permuted_source"][domain][condition]["macro_f1"],
    )


def seed_decomposition(run, kind, domain, condition, config):
    metric = run["metrics"][kind]
    fixed = metric["source_fixed"][domain][condition]["macro_f1"]
    channel = metric["channel_adapted"][domain][condition]["macro_f1"]
    oracle = metric["full_oracle"][domain][condition]["macro_f1"]
    augmented = metric["fixed_augmented"][domain][condition]["macro_f1"]
    denominator = oracle - fixed
    recovery = None
    if abs(denominator) >= config["recovery_denominator_min_abs"]:
        recovery = (augmented - fixed) / denominator
    return dict(
        channel_gap=channel - fixed,
        parameter_gap=oracle - channel,
        empirical_learnability=oracle - conservative_baseline(
            run, kind, domain, condition, config
        ),
        augmentation_recovery=recovery,
        conservative_baseline=conservative_baseline(
            run, kind, domain, condition, config
        ),
    )


def nullable_summary(values):
    valid = [float(v) for v in values if v is not None]
    if len(valid) < 2:
        return dict(raw_runs=values, valid_n=len(valid), mean=None,
                    sample_sd=None, ci95=None)
    out = summary(valid)
    out.update(raw_runs=values, valid_n=len(valid))
    return out


def aggregate(runs, config):
    domains = list(config["test_domains"])
    n_conditions = len(config["fp_ghz"])
    by_model, decomposition, controls = {}, {}, {}
    for kind in config["models"]:
        by_model[kind], decomposition[kind] = {}, {}
        for arm in config["arms"]:
            by_model[kind][arm] = {
                domain: {
                    metric: [
                        summary([
                            run["metrics"][kind][arm][domain][condition][metric]
                            for run in runs
                        ])
                        for condition in range(n_conditions)
                    ]
                    for metric in ("accuracy", "macro_f1")
                }
                for domain in domains
            }
        for domain in domains:
            decomposition[kind][domain] = []
            for condition in range(n_conditions):
                values = [
                    seed_decomposition(run, kind, domain, condition, config)
                    for run in runs
                ]
                decomposition[kind][domain].append({
                    key: (nullable_summary([value[key] for value in values])
                          if key == "augmentation_recovery"
                          else summary([value[key] for value in values]))
                    for key in values[0]
                })
        controls[kind] = {
            domain: {
                metric: summary([
                    run["noise_metrics"][kind][domain][metric] for run in runs
                ])
                for metric in ("accuracy", "macro_f1")
            }
            for domain in domains
        }
    joint = domains.index("joint_holdout")
    condition = config["fp_ghz"].index(9.5)
    primary = decomposition["mlp"][domains[joint]][condition]
    return dict(by_model=by_model, decomposition=decomposition,
                controls=controls, primary=primary)


def fit_and_record(models, model_id, features, labels, kind, seed, config):
    fitted = fit_baseline(features, labels, kind, seed, config)
    models[model_id] = fitted
    return fitted, joblib.hash(fitted)


def run_seed(seed, config, directory):
    start = time.perf_counter()
    domains = list(config["test_domains"])
    n_conditions = len(config["fp_ghz"])
    print(f"adaptation seed {seed}: source training bank", flush=True)
    source = generate_domain_bank(
        config["n_train_per_class"],
        config["source_train_seed_offset"] + seed,
        config,
        config["train_ranges"],
        config["augmentation_seed_offset"] + seed,
    )
    oracle, tests = {}, {}
    for domain, override in config["test_domains"].items():
        ranges = dict(config["train_ranges"], **override)
        print(f"adaptation seed {seed}: oracle/test {domain}", flush=True)
        oracle[domain] = generate_domain_bank(
            config["n_train_per_class"],
            config["oracle_train_seed_offset"] + seed,
            config,
            ranges,
        )
        tests[domain] = generate_domain_bank(
            config["n_test_per_class"],
            config["test_seed_offset"] + seed,
            config,
            ranges,
        )

    arrays = {"source__" + key: value for key, value in source.items()}
    for domain in domains:
        arrays.update({
            f"oracle__{domain}__{key}": value
            for key, value in oracle[domain].items()
        })
        arrays.update({
            f"test__{domain}__{key}": value
            for key, value in tests[domain].items()
        })

    permutation_rng = np.random.default_rng(
        config["permutation_seed_offset"] + seed
    )
    permuted_labels = permutation_rng.permutation(source["y"])
    arrays["source__permuted_y"] = permuted_labels
    result = dict(seed=seed, metrics={}, noise_metrics={})
    models = {}

    for kind in config["models"]:
        result["metrics"][kind] = {
            arm: {domain: [None] * n_conditions for domain in domains}
            for arm in config["arms"]
        }
        result["noise_metrics"][kind] = {}

        fixed, fixed_hash = fit_and_record(
            models, f"{kind}__source_fixed", source["raw"][0],
            source["y"], kind, seed, config
        )
        augmented, augmented_hash = fit_and_record(
            models, f"{kind}__fixed_augmented", source["aug_raw"],
            source["y"], kind, seed, config
        )
        permuted, permuted_hash = fit_and_record(
            models, f"{kind}__permuted_source", source["raw"][0],
            permuted_labels, kind, seed, config
        )

        channel_models = []
        for condition in range(n_conditions):
            fitted, digest = fit_and_record(
                models, f"{kind}__channel_adapted__{condition}",
                source["raw"][condition], source["y"], kind, seed, config
            )
            channel_models.append((fitted, digest))

        oracle_models = {}
        for domain in domains:
            oracle_models[domain] = []
            for condition in range(n_conditions):
                fitted, digest = fit_and_record(
                    models, f"{kind}__full_oracle__{domain}__{condition}",
                    oracle[domain]["raw"][condition], oracle[domain]["y"],
                    kind, seed, config
                )
                oracle_models[domain].append((fitted, digest))

        noise, noise_hash = fit_and_record(
            models, f"{kind}__negative_noise", source["noise_raw"],
            source["y"], kind, seed, config
        )

        for domain in domains:
            target = tests[domain]
            predictions = {arm: [] for arm in config["arms"]}
            for condition in range(n_conditions):
                fitted_by_arm = {
                    "source_fixed": (fixed, fixed_hash),
                    "fixed_augmented": (augmented, augmented_hash),
                    "channel_adapted": channel_models[condition],
                    "full_oracle": oracle_models[domain][condition],
                    "permuted_source": (permuted, permuted_hash),
                }
                for arm, (fitted, digest) in fitted_by_arm.items():
                    prediction = predict_baseline(fitted, target["raw"][condition])
                    if joblib.hash(fitted) != digest:
                        raise RuntimeError("prediction mutated model: " + arm)
                    predictions[arm].append(prediction)
                    result["metrics"][kind][arm][domain][condition] = (
                        classification_metrics(target["y"], prediction)
                    )
            for arm, values in predictions.items():
                arrays[f"pred__{kind}__{arm}__{domain}"] = np.asarray(values)

            noise_prediction = predict_baseline(noise, target["noise_raw"])
            if joblib.hash(noise) != noise_hash:
                raise RuntimeError("prediction mutated noise model")
            arrays[f"noise_pred__{kind}__{domain}"] = noise_prediction
            result["noise_metrics"][kind][domain] = classification_metrics(
                target["y"], noise_prediction
            )

    data_path = directory / f"seed_{seed}.npz"
    model_path = directory / f"seed_{seed}_models.joblib"
    np.savez_compressed(data_path, **arrays)
    joblib.dump(models, model_path, compress=3)
    result.update(
        data_file=str(data_path.relative_to(ROOT)).replace("\\", "/"),
        data_sha256=sha(data_path),
        model_file=str(model_path.relative_to(ROOT)).replace("\\", "/"),
        model_sha256=sha(model_path),
        elapsed_s=time.perf_counter() - start,
    )
    print(f"adaptation seed {seed}: done in {result['elapsed_s']:.1f}s", flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    config = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    versions = {
        name: importlib.metadata.version(name)
        for name in config["required_versions"]
    }
    if versions != config["required_versions"]:
        raise RuntimeError("dependency versions differ from frozen protocol: " + str(versions))
    if args.smoke:
        config.update(seeds=[0, 1], n_train_per_class=4, n_test_per_class=2)
        config["models"]["mlp"]["epochs"] = 2
        config["models"]["rf"]["n_estimators"] = 3

    relative = args.output or Path(
        "docs/validation/adaptation_gap_smoke" if args.smoke
        else "data/adaptation_gap"
    )
    directory = (ROOT / relative).resolve()
    directory.relative_to(ROOT)
    if directory.exists() and any(directory.iterdir()):
        raise FileExistsError("refusing to overwrite any existing experiment files")
    directory.mkdir(parents=True, exist_ok=True)

    result = dict(
        status="running",
        mode="smoke" if args.smoke else "frozen_full",
        config=config,
        started_utc=datetime.now(timezone.utc).isoformat(),
        protocol_sha256=sha(PROTOCOL),
        source_sha256={
            str(path.relative_to(ROOT)).replace("\\", "/"): sha(path)
            for path in SOURCES
        },
        environment=dict(
            python=platform.python_version(), numpy=np.__version__,
            scipy=scipy.__version__, dependencies=versions, thread_limit=1
        ),
        attenuation_db=(-20 * np.log10(np.abs(channel_gains(config)))).tolist(),
        runs=[],
    )
    try:
        with threadpool_limits(limits=1):
            for seed in config["seeds"]:
                result["runs"].append(run_seed(seed, config, directory))
                write_json(directory / "progress.json", result)
        result.update(aggregate(result["runs"], config))
        result.update(status="complete", completed_utc=datetime.now(timezone.utc).isoformat())
        write_json(directory / "results.json", result)
        print("PRIMARY adaptation decomposition", result["primary"], flush=True)
    except Exception as error:
        result.update(status="failed", error=f"{type(error).__name__}: {error}")
        write_json(directory / "failure.json", result)
        raise


if __name__ == "__main__":
    main()
