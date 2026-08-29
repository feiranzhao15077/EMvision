"""Independently replay and audit the paired cross-generator stress test."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parents[1] / "work/tools/robustness-python"))
sys.path.insert(0, str(ROOT))

import joblib
import numpy as np
from threadpoolctl import threadpool_limits


def verify(path):
    document = json.loads(path.read_text(encoding="utf-8"))
    config = document["config"]
    checks, failures = [], []

    def sha(file_path):
        return hashlib.sha256(file_path.read_bytes()).hexdigest()

    def check(ok, label):
        checks.append(label)
        if not ok:
            failures.append(label)

    def close(actual, expected, label):
        check(np.shape(actual) == np.shape(expected)
              and np.allclose(actual, expected, rtol=1e-10, atol=1e-12), label)

    def metrics(labels, prediction):
        matrix = np.bincount(3 * labels + prediction, minlength=9).reshape(3, 3)
        true_positive = np.diag(matrix).astype(float)
        denominator = matrix.sum(0) + matrix.sum(1)
        f1 = np.divide(2 * true_positive, denominator,
                       out=np.zeros(3), where=denominator != 0)
        return dict(accuracy=float(np.mean(labels == prediction)),
                    macro_f1=float(f1.mean()),
                    recall=(true_positive / matrix.sum(1)).tolist(),
                    confusion_matrix=matrix.tolist())

    def check_metrics(labels, prediction, saved, label):
        for key, value in metrics(labels, prediction).items():
            close(value, saved[key], label + " " + key)

    def check_summary(saved, values, label):
        values = np.asarray(values, dtype=float)
        mean, sd = float(values.mean()), float(values.std(ddof=1))
        critical = {2: 12.7062047364, 6: 2.5705818356}[len(values)]
        close(saved["raw_runs"], values, label + " runs")
        close(saved["mean"], mean, label + " mean")
        close(saved["sample_sd"], sd, label + " SD")
        close(saved["ci95"], [mean - critical * sd / np.sqrt(len(values)),
                              mean + critical * sd / np.sqrt(len(values))],
              label + " CI")

    def replay(fitted, training, testing, label):
        columns = fitted["columns"]
        close(fitted["mean"], training[:, columns].mean(0), label + " train mean")
        close(fitted["sd"], training[:, columns].std(0) + 1e-12,
              label + " train SD")
        return fitted["model"].predict(
            (testing[:, columns] - fitted["mean"]) / fitted["sd"])

    protocol = ROOT / "docs/validation/cross_generator_protocol.json"
    check(document["status"] == "complete", "completed")
    check(document["mode"] in ("frozen_full", "smoke"), "known mode")
    check(sha(protocol) == document["protocol_sha256"], "protocol hash")
    if document["mode"] == "frozen_full":
        check(config == json.loads(protocol.read_text(encoding="utf-8")),
              "full config matches protocol")
    for name, digest in document["source_sha256"].items():
        check(sha(ROOT / name) == digest, "source " + name)
    check([run["seed"] for run in document["runs"]] == config["seeds"],
          "all frozen seeds")

    domains = list(config["test_domains"])
    n_conditions = len(config["fp_ghz"])
    run_decompositions = []
    for run in document["runs"]:
        seed = run["seed"]
        data_path, model_path = ROOT / run["data_file"], ROOT / run["model_file"]
        if (data_path.resolve() != path.parent.resolve() / f"seed_{seed}.npz"
                or model_path.resolve() != path.parent.resolve() / f"seed_{seed}_models.joblib"):
            raise ValueError("unexpected model/data path; refusing to load")
        if sha(data_path) != run["data_sha256"] or sha(model_path) != run["model_sha256"]:
            raise ValueError("model/data hash mismatch; refusing to load")
        check(True, "local hashes checked before deserialization")
        models = joblib.load(model_path)
        with np.load(data_path, allow_pickle=False) as arrays:
            n_train, n_test = 3 * config["n_train_per_class"], 3 * config["n_test_per_class"]
            for prefix in ("continuous_source__", "sparse_source__"):
                check(arrays[prefix + "continuous_raw"].shape ==
                      (n_conditions, n_train, 7), prefix + " continuous shape")
                check(arrays[prefix + "sparse_raw"].shape ==
                      (n_conditions, n_train, 7), prefix + " sparse shape")
                close(np.bincount(arrays[prefix + "y"]),
                      [config["n_train_per_class"]] * 3, prefix + " class balance")
            check(not np.array_equal(arrays["continuous_source__permuted_y"],
                                     arrays["continuous_source__y"]),
                  "labels actually permuted")

            for domain, override in config["test_domains"].items():
                ranges = dict(config["train_ranges"], **override)
                for role, expected_n in (("oracle", n_train), ("test", n_test)):
                    prefix = f"{role}__{domain}__"
                    check(arrays[prefix + "sparse_raw"].shape ==
                          (n_conditions, expected_n, 7), prefix + " shape")
                    positions = arrays[prefix + "scatter_positions_fraction"]
                    weights = arrays[prefix + "scatter_weights"]
                    active = arrays[prefix + "scatter_active"]
                    jitter = config["sparse_generator"]["radial_jitter_fraction"]
                    fractions = np.asarray(config["sparse_generator"]["radial_fractions"])
                    for row, label in enumerate(arrays[prefix + "y"]):
                        n_blades = int(label + 2)
                        check(np.all(active[row, :n_blades])
                              and not np.any(active[row, n_blades:]),
                              prefix + " active blades")
                        close(weights[row, :n_blades].mean(1), np.ones(n_blades),
                              prefix + " normalized weights")
                        check(np.all(np.abs(positions[row, :n_blades] - fractions) <=
                                     jitter + 1e-12), prefix + " jitter bounds")
                    for key, column, factor in (("rotation_hz", 1, 1),
                                                ("length_m", 2, 1),
                                                ("beta_deg", 3, 180 / np.pi)):
                        values = arrays[prefix + "latent"][:, column] * factor
                        check(np.all(values >= ranges[key][0] - 1e-12)
                              and np.all(values <= ranges[key][1] + 1e-12),
                              f"{domain} {role} {key}")
                check(not set(map(tuple, arrays[f"oracle__{domain}__latent"]))
                      & set(map(tuple, arrays[f"test__{domain}__latent"])),
                      domain + " oracle/test latent separation")
                close(arrays[f"test__{domain}__noise_raw"],
                      arrays["test__in_distribution__noise_raw"],
                      domain + " paired domain test noise")
                close(arrays[f"test__{domain}__scatter_positions_fraction"],
                      arrays["test__in_distribution__scatter_positions_fraction"],
                      domain + " paired domain scatter positions")

            decomposition_by_kind = {}
            for kind in config["models"]:
                fixed = models[f"{kind}__continuous_source_fixed"]
                permuted = models[f"{kind}__permuted_continuous_source"]
                noise = models[f"{kind}__negative_noise"]
                decomposition_by_kind[kind] = {}
                for domain in domains:
                    target_prefix = f"test__{domain}__"
                    target_y = arrays[target_prefix + "y"]
                    noise_prediction = replay(
                        noise, arrays["continuous_source__noise_raw"],
                        arrays[target_prefix + "noise_raw"], "noise")
                    close(noise_prediction, arrays[f"noise_pred__{kind}__{domain}"],
                          "saved noise prediction")
                    check_metrics(target_y, noise_prediction,
                                  run["noise_metrics"][kind][domain], "noise metric")
                    decomposition_by_kind[kind][domain] = []
                    for condition in range(n_conditions):
                        fitted_by_arm = {
                            "continuous_source_fixed":
                                (fixed, arrays["continuous_source__continuous_raw"][0]),
                            "continuous_channel_adapted":
                                (models[f"{kind}__continuous_channel_adapted__{condition}"],
                                 arrays["continuous_source__continuous_raw"][condition]),
                            "sparse_channel_adapted":
                                (models[f"{kind}__sparse_channel_adapted__{condition}"],
                                 arrays["sparse_source__sparse_raw"][condition]),
                            "sparse_full_oracle":
                                (models[f"{kind}__sparse_full_oracle__{domain}__{condition}"],
                                 arrays[f"oracle__{domain}__sparse_raw"][condition]),
                            "permuted_continuous_source":
                                (permuted, arrays["continuous_source__continuous_raw"][0]),
                        }
                        scores = {}
                        for arm, (fitted, training) in fitted_by_arm.items():
                            prediction = replay(fitted, training,
                                                arrays[target_prefix + "sparse_raw"][condition],
                                                f"{kind} {arm} {domain} {condition}")
                            close(prediction, arrays[f"pred__{kind}__{arm}__{domain}"][condition],
                                  "saved prediction")
                            check_metrics(target_y, prediction,
                                          run["metrics"][kind][arm][domain][condition],
                                          "saved metric")
                            scores[arm] = metrics(target_y, prediction)["macro_f1"]
                        baseline = max(config["chance_macro_f1"],
                                       metrics(target_y, noise_prediction)["macro_f1"],
                                       scores["permuted_continuous_source"])
                        values = dict(
                            cross_channel_gap=(scores["continuous_channel_adapted"]
                                               - scores["continuous_source_fixed"]),
                            generator_gap=(scores["sparse_channel_adapted"]
                                           - scores["continuous_channel_adapted"]),
                            cross_parameter_gap=(scores["sparse_full_oracle"]
                                                 - scores["sparse_channel_adapted"]),
                            sparse_empirical_learnability=(scores["sparse_full_oracle"]
                                                          - baseline),
                            conservative_baseline=baseline,
                            total_oracle_minus_fixed=(scores["sparse_full_oracle"]
                                                      - scores["continuous_source_fixed"]),
                        )
                        close(values["cross_channel_gap"] + values["generator_gap"]
                              + values["cross_parameter_gap"],
                              values["total_oracle_minus_fixed"],
                              "additive decomposition identity")
                        decomposition_by_kind[kind][domain].append(values)
            run_decompositions.append(decomposition_by_kind)

    for kind in config["models"]:
        for arm in config["arms"]:
            for domain in domains:
                for metric in ("accuracy", "macro_f1"):
                    for condition in range(n_conditions):
                        check_summary(document["by_model"][kind][arm][domain][metric][condition],
                                      [run["metrics"][kind][arm][domain][condition][metric]
                                       for run in document["runs"]], "model aggregate")
        for domain in domains:
            for metric in ("accuracy", "macro_f1"):
                check_summary(document["controls"][kind][domain][metric],
                              [run["noise_metrics"][kind][domain][metric]
                               for run in document["runs"]], "control aggregate")
            for condition in range(n_conditions):
                for key in run_decompositions[0][kind][domain][condition]:
                    check_summary(document["decomposition"][kind][domain][condition][key],
                                  [value[kind][domain][condition][key]
                                   for value in run_decompositions],
                                  "decomposition aggregate")
    check(document["primary"] == document["decomposition"]["mlp"]["joint_holdout"]
          [config["fp_ghz"].index(9.5)], "primary frozen location")
    return dict(status="passed" if not failures else "failed",
                checks=len(checks), failures=failures,
                results_sha256=sha(path), verifier_sha256=sha(Path(__file__)),
                scope=("Local saved-model replay, train-only scaling, paired sparse tests, "
                       "scatter-rule audits, negative controls, additive decomposition and "
                       "hashes; no measured or physical validation."))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    directory = ROOT / ("docs/validation/cross_generator_smoke" if args.smoke
                        else "data/cross_generator")
    with threadpool_limits(limits=1):
        report = verify(directory / "results.json")
    output = ROOT / "docs/validation" / (
        "cross_generator_smoke_verification.json" if args.smoke
        else "cross_generator_verification.json")
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return int(bool(report["failures"]))


if __name__ == "__main__":
    sys.exit(main())
