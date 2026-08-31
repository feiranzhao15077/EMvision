"""Run the frozen paired continuous-to-sparse generator stress test."""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parents[1] / "work/tools/robustness-python"))
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import joblib
import numpy as np
import scipy
from threadpoolctl import threadpool_limits

from src.cross_generator import generate_paired_generator_bank
from src.robustness_diagnostics import classification_metrics, channel_gains
from src.robustness_generalization import fit_baseline, predict_baseline
from run_robustness_stage1 import summary, write_json


PROTOCOL = ROOT / "docs/validation/cross_generator_protocol.json"
SOURCES = [
    Path(__file__),
    ROOT / "src/cross_generator.py",
    ROOT / "src/robustness_generalization.py",
    ROOT / "src/robustness_diagnostics.py",
    ROOT / "src/recognition.py",
    ROOT / "src/recognition_data.py",
    ROOT / "src/micro_doppler.py",
    ROOT / "src/experiment_protocol.py",
    ROOT / "src/fdtd_plasma.py",
    ROOT / "src/constants.py",
]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compact_bank(bank):
    """Discard the large time-domain noise after recording its exact digest."""
    noise = bank.pop("noise")
    digest = hashlib.sha256(np.ascontiguousarray(noise).view(np.uint8)).hexdigest()
    return bank, digest


def conservative_baseline(run, kind, domain, condition, config):
    return max(
        float(config["chance_macro_f1"]),
        run["noise_metrics"][kind][domain]["macro_f1"],
        run["metrics"][kind]["permuted_continuous_source"][domain][condition]["macro_f1"],
    )


def seed_decomposition(run, kind, domain, condition, config):
    metric = run["metrics"][kind]
    fixed = metric["continuous_source_fixed"][domain][condition]["macro_f1"]
    channel = metric["continuous_channel_adapted"][domain][condition]["macro_f1"]
    generator = metric["sparse_channel_adapted"][domain][condition]["macro_f1"]
    oracle = metric["sparse_full_oracle"][domain][condition]["macro_f1"]
    baseline = conservative_baseline(run, kind, domain, condition, config)
    return dict(
        cross_channel_gap=channel - fixed,
        generator_gap=generator - channel,
        cross_parameter_gap=oracle - generator,
        sparse_empirical_learnability=oracle - baseline,
        conservative_baseline=baseline,
        total_oracle_minus_fixed=oracle - fixed,
    )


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
                        summary([run["metrics"][kind][arm][domain][condition][metric]
                                 for run in runs])
                        for condition in range(n_conditions)
                    ]
                    for metric in ("accuracy", "macro_f1")
                }
                for domain in domains
            }
        for domain in domains:
            decomposition[kind][domain] = []
            for condition in range(n_conditions):
                values = [seed_decomposition(run, kind, domain, condition, config)
                          for run in runs]
                decomposition[kind][domain].append({
                    key: summary([value[key] for value in values]) for key in values[0]
                })
        controls[kind] = {
            domain: {
                metric: summary([run["noise_metrics"][kind][domain][metric]
                                 for run in runs])
                for metric in ("accuracy", "macro_f1")
            }
            for domain in domains
        }
    primary = decomposition["mlp"]["joint_holdout"][config["fp_ghz"].index(9.5)]
    return dict(by_model=by_model, decomposition=decomposition,
                controls=controls, primary=primary)


def fit_and_record(models, model_id, features, labels, kind, seed, config):
    fitted = fit_baseline(features, labels, kind, seed, config)
    models[model_id] = fitted
    return fitted, joblib.hash(fitted)


def make_bank(n_per_class, latent_seed, config, ranges):
    bank = generate_paired_generator_bank(
        n_per_class, latent_seed,
        config["scatter_seed_offset"] + latent_seed,
        config, ranges,
    )
    return compact_bank(bank)


def run_seed(seed, config, directory):
    started = time.perf_counter()
    domains = list(config["test_domains"])
    n_conditions = len(config["fp_ghz"])
    print(f"cross-generator seed {seed}: continuous source bank", flush=True)
    continuous_source, source_noise_digest = make_bank(
        config["n_train_per_class"], config["source_train_seed_offset"] + seed,
        config, config["train_ranges"])
    print(f"cross-generator seed {seed}: sparse source bank", flush=True)
    sparse_source, sparse_source_noise_digest = make_bank(
        config["n_train_per_class"], config["sparse_train_seed_offset"] + seed,
        config, config["train_ranges"])

    oracle, tests, noise_digests = {}, {}, {}
    for domain, override in config["test_domains"].items():
        ranges = dict(config["train_ranges"], **override)
        print(f"cross-generator seed {seed}: sparse oracle/test {domain}", flush=True)
        oracle[domain], oracle_digest = make_bank(
            config["n_train_per_class"], config["sparse_train_seed_offset"] + seed,
            config, ranges)
        tests[domain], test_digest = make_bank(
            config["n_test_per_class"], config["test_seed_offset"] + seed,
            config, ranges)
        noise_digests[domain] = dict(oracle=oracle_digest, test=test_digest)

    keep = ("continuous_raw", "sparse_raw", "y", "latent", "noise_raw",
            "continuous_clean_power", "sparse_clean_power",
            "scatter_positions_fraction", "scatter_weights", "scatter_active")
    arrays = {"continuous_source__" + key: continuous_source[key] for key in keep}
    arrays.update({"sparse_source__" + key: sparse_source[key] for key in keep})
    for domain in domains:
        arrays.update({f"oracle__{domain}__{key}": oracle[domain][key] for key in keep})
        arrays.update({f"test__{domain}__{key}": tests[domain][key] for key in keep})

    permutation_rng = np.random.default_rng(config["permutation_seed_offset"] + seed)
    permuted_labels = permutation_rng.permutation(continuous_source["y"])
    arrays["continuous_source__permuted_y"] = permuted_labels
    result = dict(
        seed=seed, metrics={}, noise_metrics={},
        noise_sha256=dict(continuous_source=source_noise_digest,
                          sparse_source=sparse_source_noise_digest,
                          domains=noise_digests),
    )
    models = {}

    for kind in config["models"]:
        result["metrics"][kind] = {
            arm: {domain: [None] * n_conditions for domain in domains}
            for arm in config["arms"]
        }
        result["noise_metrics"][kind] = {}
        fixed, fixed_hash = fit_and_record(
            models, f"{kind}__continuous_source_fixed",
            continuous_source["continuous_raw"][0], continuous_source["y"],
            kind, seed, config)
        permuted, permuted_hash = fit_and_record(
            models, f"{kind}__permuted_continuous_source",
            continuous_source["continuous_raw"][0], permuted_labels,
            kind, seed, config)
        noise, noise_hash = fit_and_record(
            models, f"{kind}__negative_noise", continuous_source["noise_raw"],
            continuous_source["y"], kind, seed, config)

        continuous_channel, sparse_channel = [], []
        for condition in range(n_conditions):
            continuous_channel.append(fit_and_record(
                models, f"{kind}__continuous_channel_adapted__{condition}",
                continuous_source["continuous_raw"][condition],
                continuous_source["y"], kind, seed, config))
            sparse_channel.append(fit_and_record(
                models, f"{kind}__sparse_channel_adapted__{condition}",
                sparse_source["sparse_raw"][condition], sparse_source["y"],
                kind, seed, config))

        oracle_models = {}
        for domain in domains:
            oracle_models[domain] = []
            for condition in range(n_conditions):
                oracle_models[domain].append(fit_and_record(
                    models, f"{kind}__sparse_full_oracle__{domain}__{condition}",
                    oracle[domain]["sparse_raw"][condition], oracle[domain]["y"],
                    kind, seed, config))

        for domain in domains:
            target = tests[domain]
            predictions = {arm: [] for arm in config["arms"]}
            for condition in range(n_conditions):
                fitted_by_arm = {
                    "continuous_source_fixed": (fixed, fixed_hash),
                    "continuous_channel_adapted": continuous_channel[condition],
                    "sparse_channel_adapted": sparse_channel[condition],
                    "sparse_full_oracle": oracle_models[domain][condition],
                    "permuted_continuous_source": (permuted, permuted_hash),
                }
                for arm, (fitted, digest) in fitted_by_arm.items():
                    prediction = predict_baseline(fitted, target["sparse_raw"][condition])
                    if joblib.hash(fitted) != digest:
                        raise RuntimeError("prediction mutated model: " + arm)
                    predictions[arm].append(prediction)
                    result["metrics"][kind][arm][domain][condition] = (
                        classification_metrics(target["y"], prediction))
            for arm, values in predictions.items():
                arrays[f"pred__{kind}__{arm}__{domain}"] = np.asarray(values)
            noise_prediction = predict_baseline(noise, target["noise_raw"])
            if joblib.hash(noise) != noise_hash:
                raise RuntimeError("prediction mutated noise model")
            arrays[f"noise_pred__{kind}__{domain}"] = noise_prediction
            result["noise_metrics"][kind][domain] = classification_metrics(
                target["y"], noise_prediction)

    data_path = directory / f"seed_{seed}.npz"
    model_path = directory / f"seed_{seed}_models.joblib"
    np.savez_compressed(data_path, **arrays)
    joblib.dump(models, model_path, compress=3)
    result.update(
        data_file=str(data_path.relative_to(ROOT)).replace("\\", "/"),
        data_sha256=sha(data_path),
        model_file=str(model_path.relative_to(ROOT)).replace("\\", "/"),
        model_sha256=sha(model_path),
        elapsed_s=time.perf_counter() - started,
    )
    print(f"cross-generator seed {seed}: done in {result['elapsed_s']:.1f}s", flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--seed-count", type=int, help="override formal seed IDs to range(seed-count)")
    args = parser.parse_args()
    config = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    if args.seed_count is not None:
        if args.seed_count < 1:
            raise ValueError("seed-count must be positive")
        config["seeds"] = list(range(args.seed_count))
    required = {name: importlib.metadata.version(name)
                for name in ("numpy", "scipy", "scikit-learn", "joblib")}
    if args.smoke:
        config.update(seeds=[0, 1], n_train_per_class=4, n_test_per_class=2)
        config["models"]["mlp"]["epochs"] = 2
        config["models"]["rf"]["n_estimators"] = 3
    relative = args.output or Path(
        "docs/validation/cross_generator_smoke" if args.smoke
        else "data/cross_generator")
    directory = (ROOT / relative).resolve()
    directory.relative_to(ROOT)
    if directory.exists() and any(directory.iterdir()):
        raise FileExistsError("refusing to overwrite any existing experiment files")
    directory.mkdir(parents=True, exist_ok=True)
    result = dict(
        status="running", mode="smoke" if args.smoke else "frozen_full",
        config=config, started_utc=datetime.now(timezone.utc).isoformat(),
        protocol_sha256=sha(PROTOCOL),
        source_sha256={str(path.relative_to(ROOT)).replace("\\", "/"): sha(path)
                       for path in SOURCES},
        environment=dict(python=platform.python_version(), numpy=np.__version__,
                         scipy=scipy.__version__, dependencies=required,
                         thread_limit=1),
        attenuation_db=(-20 * np.log10(np.abs(channel_gains(config)))).tolist(),
        runs=[],
    )
    try:
        with threadpool_limits(limits=1):
            for seed in config["seeds"]:
                result["runs"].append(run_seed(seed, config, directory))
                write_json(directory / "progress.json", result)
        result.update(aggregate(result["runs"], config))
        result.update(status="complete",
                      completed_utc=datetime.now(timezone.utc).isoformat())
        write_json(directory / "results.json", result)
        print("PRIMARY cross-generator decomposition", result["primary"], flush=True)
    except Exception as error:
        result.update(status="failed", error=f"{type(error).__name__}: {error}")
        write_json(directory / "failure.json", result)
        raise


if __name__ == "__main__":
    main()
