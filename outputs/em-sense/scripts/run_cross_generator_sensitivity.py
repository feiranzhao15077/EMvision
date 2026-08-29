"""Run the frozen one-factor cross-generator sensitivity appendix."""
import argparse
from datetime import datetime, timezone
import hashlib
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
from threadpoolctl import threadpool_limits

from src.cross_generator import generate_paired_generator_bank
from src.robustness_diagnostics import classification_metrics
from src.robustness_generalization import fit_baseline, predict_baseline
from run_robustness_stage1 import summary, write_json


PROTOCOL = ROOT / "docs/validation/cross_generator_sensitivity_protocol.json"
SOURCES = [Path(__file__), ROOT / "src/cross_generator.py",
           ROOT / "src/robustness_generalization.py",
           ROOT / "src/robustness_diagnostics.py", ROOT / "src/recognition.py",
           ROOT / "src/recognition_data.py", ROOT / "src/micro_doppler.py",
           ROOT / "src/experiment_protocol.py", ROOT / "src/fdtd_plasma.py",
           ROOT / "src/constants.py"]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def runtime_config(protocol, sparse):
    keys = ("fp_ghz", "carrier_hz", "collision_hz", "thickness_m",
            "sample_rate_hz", "duration_s", "reference_snr_db")
    config = {key: protocol[key] for key in keys}
    config["sparse_generator"] = dict(protocol["fixed_sparse_rules"], **sparse)
    config["models"] = {"mlp": dict(protocol["model"])}
    return config


def make_bank(n, latent_seed, protocol, sparse, ranges):
    config = runtime_config(protocol, sparse)
    bank = generate_paired_generator_bank(
        n, latent_seed, protocol["scatter_seed_offset"] + latent_seed,
        config, ranges)
    bank.pop("noise")
    return bank


def fit_record(models, key, x, y, seed, config):
    fitted = fit_baseline(x, y, "mlp", seed, config)
    models[key] = fitted
    return fitted, joblib.hash(fitted)


def score(fitted, digest, x, y):
    prediction = predict_baseline(fitted, x)
    if joblib.hash(fitted) != digest:
        raise RuntimeError("prediction mutated fitted model")
    return prediction, classification_metrics(y, prediction)


def decomposition(metrics, noise_metric, chance):
    fixed = metrics["continuous_source_fixed"]["macro_f1"]
    channel = metrics["continuous_channel_adapted"]["macro_f1"]
    sparse = metrics["sparse_channel_adapted"]["macro_f1"]
    oracle = metrics["sparse_full_oracle"]["macro_f1"]
    baseline = max(chance, noise_metric["macro_f1"],
                   metrics["permuted_continuous_source"]["macro_f1"])
    return dict(cross_channel_gap=channel - fixed,
                generator_gap=sparse - channel,
                cross_parameter_gap=oracle - sparse,
                sparse_empirical_learnability=oracle - baseline,
                conservative_baseline=baseline,
                total_oracle_minus_fixed=oracle - fixed)


def run_seed(seed, protocol, directory):
    started = time.perf_counter()
    baseline_sparse = protocol["configurations"]["baseline_n5_sigma025"]
    config = runtime_config(protocol, baseline_sparse)
    condition = protocol["fp_ghz"].index(protocol["selected_condition_ghz"])
    print(f"sensitivity seed {seed}: shared continuous source", flush=True)
    source = make_bank(protocol["n_train_per_class"],
                       protocol["source_train_seed_offset"] + seed,
                       protocol, baseline_sparse, protocol["train_ranges"])
    rng = np.random.default_rng(protocol["permutation_seed_offset"] + seed)
    permuted_y = rng.permutation(source["y"])
    models, arrays = {}, {
        "source__continuous_raw": source["continuous_raw"][condition],
        "source__noise_raw": source["noise_raw"], "source__y": source["y"],
        "source__permuted_y": permuted_y,
    }
    fixed = fit_record(models, "continuous_source_fixed",
                       source["continuous_raw"][0], source["y"], seed, config)
    channel = fit_record(models, "continuous_channel_adapted",
                         source["continuous_raw"][condition], source["y"], seed, config)
    permuted = fit_record(models, "permuted_continuous_source",
                          source["continuous_raw"][0], permuted_y, seed, config)
    noise = fit_record(models, "negative_noise", source["noise_raw"],
                       source["y"], seed, config)
    arrays["source__continuous_raw_zero"] = source["continuous_raw"][0]
    result = dict(seed=seed, configurations={})

    for name, sparse in protocol["configurations"].items():
        print(f"sensitivity seed {seed}: {name}", flush=True)
        local_config = runtime_config(protocol, sparse)
        sparse_source = make_bank(protocol["n_train_per_class"],
                                  protocol["sparse_train_seed_offset"] + seed,
                                  protocol, sparse, protocol["train_ranges"])
        oracle = make_bank(protocol["n_train_per_class"],
                           protocol["sparse_train_seed_offset"] + seed,
                           protocol, sparse, protocol["test_ranges"])
        target = make_bank(protocol["n_test_per_class"],
                           protocol["test_seed_offset"] + seed,
                           protocol, sparse, protocol["test_ranges"])
        prefix = name + "__"
        for role, bank in (("train", sparse_source), ("oracle", oracle),
                           ("test", target)):
            for key in ("sparse_raw", "y", "latent", "noise_raw",
                        "scatter_positions_fraction", "scatter_weights",
                        "scatter_active"):
                value = bank[key]
                arrays[prefix + role + "__" + key] = (
                    value[condition] if key == "sparse_raw" else value)
        sparse_model = fit_record(models, prefix + "sparse_channel_adapted",
                                  sparse_source["sparse_raw"][condition],
                                  sparse_source["y"], seed, local_config)
        oracle_model = fit_record(models, prefix + "sparse_full_oracle",
                                  oracle["sparse_raw"][condition], oracle["y"],
                                  seed, local_config)
        fitted = {"continuous_source_fixed": fixed,
                  "continuous_channel_adapted": channel,
                  "sparse_channel_adapted": sparse_model,
                  "sparse_full_oracle": oracle_model,
                  "permuted_continuous_source": permuted}
        metrics = {}
        for arm, model in fitted.items():
            prediction, metrics[arm] = score(
                model[0], model[1], target["sparse_raw"][condition], target["y"])
            arrays[prefix + "pred__" + arm] = prediction
        noise_prediction, noise_metric = score(
            noise[0], noise[1], target["noise_raw"], target["y"])
        arrays[prefix + "noise_pred"] = noise_prediction
        result["configurations"][name] = dict(
            metrics=metrics, noise_metric=noise_metric,
            decomposition=decomposition(metrics, noise_metric,
                                        protocol["chance_macro_f1"]))

    data_path = directory / f"seed_{seed}.npz"
    model_path = directory / f"seed_{seed}_models.joblib"
    np.savez_compressed(data_path, **arrays)
    joblib.dump(models, model_path, compress=3)
    result.update(data_file=str(data_path.relative_to(ROOT)).replace("\\", "/"),
                  data_sha256=sha(data_path),
                  model_file=str(model_path.relative_to(ROOT)).replace("\\", "/"),
                  model_sha256=sha(model_path),
                  elapsed_s=time.perf_counter() - started)
    print(f"sensitivity seed {seed}: done in {result['elapsed_s']:.1f}s", flush=True)
    return result


def aggregate(runs, protocol):
    output = {}
    for name in protocol["configurations"]:
        output[name] = dict(
            metrics={arm: {metric: summary([
                run["configurations"][name]["metrics"][arm][metric] for run in runs])
                for metric in ("accuracy", "macro_f1")} for arm in protocol["arms"]},
            noise_metric={metric: summary([
                run["configurations"][name]["noise_metric"][metric] for run in runs])
                for metric in ("accuracy", "macro_f1")},
            decomposition={key: summary([
                run["configurations"][name]["decomposition"][key] for run in runs])
                for key in runs[0]["configurations"][name]["decomposition"]},
        )
        gaps = output[name]["decomposition"]["generator_gap"]["raw_runs"]
        output[name]["generator_gap_sign"] = dict(
            positive=sum(value > 0 for value in gaps),
            zero=sum(value == 0 for value in gaps),
            negative=sum(value < 0 for value in gaps))
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    if args.smoke:
        protocol.update(seeds=[0, 1], n_train_per_class=4, n_test_per_class=2)
        protocol["model"]["epochs"] = 2
    directory = ROOT / ("docs/validation/cross_generator_sensitivity_smoke"
                        if args.smoke else "data/cross_generator_sensitivity")
    if directory.exists() and any(directory.iterdir()):
        raise FileExistsError("refusing to overwrite existing sensitivity output")
    directory.mkdir(parents=True, exist_ok=True)
    result = dict(status="running", mode="smoke" if args.smoke else "frozen_full",
                  protocol=protocol, protocol_sha256=sha(PROTOCOL),
                  source_sha256={str(p.relative_to(ROOT)).replace("\\", "/"): sha(p)
                                 for p in SOURCES},
                  started_utc=datetime.now(timezone.utc).isoformat(),
                  environment=dict(python=platform.python_version(), thread_limit=1),
                  runs=[])
    try:
        with threadpool_limits(limits=1):
            for seed in protocol["seeds"]:
                result["runs"].append(run_seed(seed, protocol, directory))
                write_json(directory / "progress.json", result)
        result["aggregate"] = aggregate(result["runs"], protocol)
        result.update(status="complete",
                      completed_utc=datetime.now(timezone.utc).isoformat())
        write_json(directory / "results.json", result)
        print("SENSITIVITY generator gaps", {
            name: value["decomposition"]["generator_gap"]
            for name, value in result["aggregate"].items()}, flush=True)
    except Exception as error:
        result.update(status="failed", error=f"{type(error).__name__}: {error}")
        write_json(directory / "failure.json", result)
        raise


if __name__ == "__main__":
    main()
