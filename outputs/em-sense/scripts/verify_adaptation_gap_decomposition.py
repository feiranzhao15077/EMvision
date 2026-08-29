"""Independently replay the local adaptation-gap experiment and summaries."""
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
        check(
            np.shape(actual) == np.shape(expected)
            and np.allclose(actual, expected, rtol=1e-10, atol=1e-12),
            label,
        )

    def metrics(labels, prediction):
        matrix = np.bincount(3 * labels + prediction, minlength=9).reshape(3, 3)
        true_positive = np.diag(matrix).astype(float)
        denominator = matrix.sum(0) + matrix.sum(1)
        f1 = np.divide(
            2 * true_positive, denominator,
            out=np.zeros(3), where=denominator != 0
        )
        return dict(
            accuracy=float(np.mean(labels == prediction)),
            macro_f1=float(f1.mean()),
            recall=(true_positive / matrix.sum(1)).tolist(),
            confusion_matrix=matrix.tolist(),
        )

    def check_metrics(labels, prediction, saved, label):
        for key, value in metrics(labels, prediction).items():
            close(value, saved[key], label + " " + key)

    def check_summary(saved, values, label):
        values = np.asarray(values, dtype=float)
        mean = float(values.mean())
        sd = float(values.std(ddof=1))
        critical = {2: 12.7062047364, 6: 2.5705818356}[len(values)]
        close(saved["raw_runs"], values, label + " runs")
        close(saved["mean"], mean, label + " mean")
        close(saved["sample_sd"], sd, label + " SD")
        close(
            saved["ci95"],
            [mean - critical * sd / np.sqrt(len(values)),
             mean + critical * sd / np.sqrt(len(values))],
            label + " CI",
        )

    def check_nullable_summary(saved, values, label):
        valid = [float(value) for value in values if value is not None]
        check(saved["raw_runs"] == values, label + " runs with nulls")
        check(saved["valid_n"] == len(valid), label + " valid n")
        if len(valid) < 2:
            check(saved["mean"] is None and saved["sample_sd"] is None
                  and saved["ci95"] is None, label + " undefined summary")
        else:
            check_summary(saved, valid, label)

    def replay(fitted, training, testing, label):
        columns = fitted["columns"]
        close(fitted["mean"], training[:, columns].mean(0), label + " train mean")
        close(fitted["sd"], training[:, columns].std(0) + 1e-12, label + " train SD")
        return fitted["model"].predict(
            (testing[:, columns] - fitted["mean"]) / fitted["sd"]
        )

    protocol = ROOT / "docs/validation/adaptation_gap_protocol.json"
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
        data_path = ROOT / run["data_file"]
        model_path = ROOT / run["model_file"]
        expected_data = path.parent.resolve() / f"seed_{seed}.npz"
        expected_model = path.parent.resolve() / f"seed_{seed}_models.joblib"
        if data_path.resolve() != expected_data or model_path.resolve() != expected_model:
            raise ValueError("unexpected model/data path; refusing to load")
        if sha(data_path) != run["data_sha256"] or sha(model_path) != run["model_sha256"]:
            raise ValueError("model/data hash mismatch; refusing to load")
        check(True, "local hashes checked before deserialization")
        models = joblib.load(model_path)
        with np.load(data_path, allow_pickle=False) as arrays:
            n_train = 3 * config["n_train_per_class"]
            n_test = 3 * config["n_test_per_class"]
            check(arrays["source__raw"].shape == (n_conditions, n_train, 7),
                  "source shape")
            check(arrays["source__aug_raw"].shape == (n_train, 7),
                  "augmentation budget")
            close(np.bincount(arrays["source__y"]),
                  [config["n_train_per_class"]] * 3, "source balance")
            check(not np.array_equal(arrays["source__permuted_y"], arrays["source__y"]),
                  "labels actually permuted")

            for domain, override in config["test_domains"].items():
                ranges = dict(config["train_ranges"], **override)
                oracle_prefix = f"oracle__{domain}__"
                test_prefix = f"test__{domain}__"
                check(arrays[oracle_prefix + "raw"].shape == (n_conditions, n_train, 7),
                      domain + " oracle shape")
                check(arrays[test_prefix + "raw"].shape == (n_conditions, n_test, 7),
                      domain + " test shape")
                check(
                    not set(map(tuple, arrays[oracle_prefix + "latent"]))
                    & set(map(tuple, arrays[test_prefix + "latent"])),
                    domain + " oracle/test latent separation",
                )
                for key, column, factor in (
                    ("rotation_hz", 1, 1),
                    ("length_m", 2, 1),
                    ("beta_deg", 3, 180 / np.pi),
                ):
                    for prefix, role in ((oracle_prefix, "oracle"),
                                         (test_prefix, "test")):
                        values = arrays[prefix + "latent"][:, column] * factor
                        check(np.all(values >= ranges[key][0] - 1e-12)
                              and np.all(values <= ranges[key][1] + 1e-12),
                              f"{domain} {role} {key}")
                close(arrays[test_prefix + "noise_raw"],
                      arrays["test__in_distribution__noise_raw"],
                      domain + " paired test noise")
                close(arrays[oracle_prefix + "noise_raw"],
                      arrays["oracle__in_distribution__noise_raw"],
                      domain + " paired oracle noise")

            decomposition_by_kind = {}
            for kind in config["models"]:
                fixed = models[f"{kind}__source_fixed"]
                augmented = models[f"{kind}__fixed_augmented"]
                permuted = models[f"{kind}__permuted_source"]
                noise = models[f"{kind}__negative_noise"]
                decomposition_by_kind[kind] = {}
                for domain in domains:
                    target_prefix = f"test__{domain}__"
                    target_y = arrays[target_prefix + "y"]
                    noise_prediction = replay(
                        noise, arrays["source__noise_raw"],
                        arrays[target_prefix + "noise_raw"], "noise"
                    )
                    close(noise_prediction, arrays[f"noise_pred__{kind}__{domain}"],
                          "saved noise prediction")
                    check_metrics(target_y, noise_prediction,
                                  run["noise_metrics"][kind][domain], "noise metric")
                    decomposition_by_kind[kind][domain] = []
                    for condition in range(n_conditions):
                        fitted_by_arm = {
                            "source_fixed": (fixed, arrays["source__raw"][0]),
                            "fixed_augmented": (augmented, arrays["source__aug_raw"]),
                            "channel_adapted": (
                                models[f"{kind}__channel_adapted__{condition}"],
                                arrays["source__raw"][condition],
                            ),
                            "full_oracle": (
                                models[f"{kind}__full_oracle__{domain}__{condition}"],
                                arrays[f"oracle__{domain}__raw"][condition],
                            ),
                            "permuted_source": (permuted, arrays["source__raw"][0]),
                        }
                        scores = {}
                        for arm, (fitted, training) in fitted_by_arm.items():
                            prediction = replay(
                                fitted, training, arrays[target_prefix + "raw"][condition],
                                f"{kind} {arm} {domain} {condition}"
                            )
                            close(
                                prediction,
                                arrays[f"pred__{kind}__{arm}__{domain}"][condition],
                                "saved prediction",
                            )
                            check_metrics(
                                target_y, prediction,
                                run["metrics"][kind][arm][domain][condition],
                                "saved metric",
                            )
                            scores[arm] = metrics(target_y, prediction)["macro_f1"]
                        baseline = max(
                            config["chance_macro_f1"],
                            metrics(target_y, noise_prediction)["macro_f1"],
                            scores["permuted_source"],
                        )
                        denominator = scores["full_oracle"] - scores["source_fixed"]
                        recovery = None
                        if abs(denominator) >= config["recovery_denominator_min_abs"]:
                            recovery = ((scores["fixed_augmented"] - scores["source_fixed"])
                                        / denominator)
                        decomposition_by_kind[kind][domain].append(dict(
                            channel_gap=scores["channel_adapted"] - scores["source_fixed"],
                            parameter_gap=scores["full_oracle"] - scores["channel_adapted"],
                            empirical_learnability=scores["full_oracle"] - baseline,
                            augmentation_recovery=recovery,
                            conservative_baseline=baseline,
                        ))
            run_decompositions.append(decomposition_by_kind)

    for kind in config["models"]:
        for arm in config["arms"]:
            for domain in domains:
                for metric in ("accuracy", "macro_f1"):
                    for condition in range(n_conditions):
                        values = [
                            run["metrics"][kind][arm][domain][condition][metric]
                            for run in document["runs"]
                        ]
                        check_summary(
                            document["by_model"][kind][arm][domain][metric][condition],
                            values, "model aggregate"
                        )
        for domain in domains:
            for metric in ("accuracy", "macro_f1"):
                check_summary(
                    document["controls"][kind][domain][metric],
                    [run["noise_metrics"][kind][domain][metric]
                     for run in document["runs"]],
                    "control aggregate",
                )
            for condition in range(n_conditions):
                for key in ("channel_gap", "parameter_gap",
                            "empirical_learnability", "conservative_baseline"):
                    check_summary(
                        document["decomposition"][kind][domain][condition][key],
                        [value[kind][domain][condition][key]
                         for value in run_decompositions],
                        "decomposition aggregate",
                    )
                check_nullable_summary(
                    document["decomposition"][kind][domain][condition]["augmentation_recovery"],
                    [value[kind][domain][condition]["augmentation_recovery"]
                     for value in run_decompositions],
                    "recovery aggregate",
                )

    primary = document["decomposition"]["mlp"]["joint_holdout"][
        config["fp_ghz"].index(9.5)
    ]
    check(document["primary"] == primary, "primary frozen location")
    return dict(
        status="passed" if not failures else "failed",
        checks=len(checks), failures=failures,
        results_sha256=sha(path), verifier_sha256=sha(Path(__file__)),
        scope=("Local saved-model replay, train-only scaling, paired tests, "
               "negative controls, decomposition metrics and hashes; no measured "
               "or physical validation."),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    directory = ROOT / (
        "docs/validation/adaptation_gap_smoke" if args.smoke
        else "data/adaptation_gap"
    )
    with threadpool_limits(limits=1):
        report = verify(directory / "results.json")
    output = ROOT / "docs/validation" / (
        "adaptation_gap_smoke_verification.json" if args.smoke
        else "adaptation_gap_verification.json"
    )
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return int(bool(report["failures"]))


if __name__ == "__main__":
    sys.exit(main())
