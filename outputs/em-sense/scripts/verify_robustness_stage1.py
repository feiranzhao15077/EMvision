"""Replay stored weights/predictions and independently recompute stage-one metrics."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def verify(result_path):
    data = json.loads(result_path.read_text(encoding="utf-8"))
    checks, failures = [], []

    def check(ok, message):
        checks.append(message)
        if not ok:
            failures.append(message)

    def close(a, b, message):
        check(np.shape(a) == np.shape(b) and np.allclose(a, b, rtol=1e-10, atol=1e-12), message)

    def metrics(y, prediction):
        cm = np.bincount(3 * y + prediction, minlength=9).reshape(3, 3)
        tp = np.diag(cm).astype(float)
        denom = cm.sum(0) + cm.sum(1)
        f1 = np.divide(2 * tp, denom, out=np.zeros(3), where=denom > 0)
        return dict(accuracy=float(np.mean(y == prediction)), macro_f1=float(f1.mean()),
                    recall=(tp / cm.sum(1)).tolist(), confusion_matrix=cm.tolist())

    def check_metrics(actual, saved, name):
        for key in actual:
            close(actual[key], saved[key], name + ": " + key)

    def check_summary(saved, values, name):
        values = np.asarray(values)
        n = len(values)
        close(saved["raw_runs"], values, name + ": runs")
        mean, sd = float(values.mean()), float(values.std(ddof=1))
        critical = {2: 12.7062047364, 6: 2.5705818356}[n]
        close(saved["mean"], mean, name + ": mean")
        close(saved["sample_sd"], sd, name + ": SD")
        close(saved["ci95"], [mean-critical*sd/np.sqrt(n), mean+critical*sd/np.sqrt(n)], name + ": CI")

    def replay(z, prefix, x, training):
        cols = z[prefix + "columns"]
        mu, sd = z[prefix + "mean"], z[prefix + "sd"]
        close(mu, training[:, cols].mean(0), prefix + "training mean")
        close(sd, training[:, cols].std(0) + 1e-12, prefix + "training SD")
        hidden = np.maximum(((x[:, cols] - mu) / sd) @ z[prefix + "W1"] + z[prefix + "b1"], 0)
        return np.argmax(hidden @ z[prefix + "W2"] + z[prefix + "b2"], axis=1)

    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    check(data["status"] == "complete", "experiment completed")
    check(data["mode"] in ("frozen_full", "smoke"), "known mode")
    protocol_path = ROOT / "docs/validation/robustness_stage1_protocol.json"
    check(sha(protocol_path) == data["protocol_sha256"], "frozen protocol hash")
    if data["mode"] == "frozen_full":
        check(json.loads(protocol_path.read_text()) == data["config"], "full config equals frozen config")
    for path, digest in data["source_sha256"].items():
        check(sha(ROOT / path) == digest, "source hash: " + path)
    config = data["config"]
    check([r["seed"] for r in data["runs"]] == config["seeds"], "all frozen seeds recorded in order")
    nc = len(config["fp_ghz"])
    for run in data["runs"]:
        path = (ROOT / run["data_file"]).resolve()
        path.relative_to(ROOT)
        check(sha(path) == run["data_sha256"], "data hash: " + path.name)
        with np.load(path, allow_pickle=False) as z:
            for split in ("train", "test"):
                n = config[f"n_{split}_per_class"]
                check(z[split + "_raw"].shape == (nc, 3*n, 7), split + " sample budget")
                close(np.bincount(z[split + "_y"]), [n]*3, split + " class balance")
                close(z[split + "_latent"][:, 0]-2, z[split + "_y"], split + " labels match metadata")
            check(z["train_aug_raw"].shape == z["train_raw"][0].shape, "augmentation keeps sample budget")
            low, high = config["augmentation_attenuation_db"]
            check(np.all((z["train_aug_attenuation_db"] >= low) &
                         (z["train_aug_attenuation_db"] <= high)), "augmentation within frozen range")
            check(not set(map(tuple, z["train_latent"])) & set(map(tuple, z["test_latent"])), "no shared train/test latent rows")
            close(z["test_scaled_rms"], np.broadcast_to(z["test_rms"][0], z["test_scaled_rms"].shape), "observed RMS scale invariance")
            close(run["scaled_rms_feature_max_abs_difference"],
                  np.max(np.abs(z["test_scaled_rms"]-z["test_rms"][0])), "recorded scale residual")
            y = z["test_y"]
            for arm in config["arms"]:
                for ci in range(nc):
                    feature = "rms" if arm == "fixed_rms" else "raw"
                    training = (z["train_raw"][ci] if arm == "per_condition" else
                                z["train_aug_raw"] if arm == "fixed_augmented" else
                                z["train_" + feature][0])
                    model_id = arm + (f"_{ci}" if arm == "per_condition" else "")
                    prefix = "model_" + model_id + "_"
                    prediction = replay(z, prefix, z["test_" + feature][ci], training)
                    close(prediction, z["pred_" + arm][ci], prefix + "replayed prediction")
                    check_metrics(metrics(y, prediction), run["metrics"][arm][ci], prefix + str(ci))
                    digest = hashlib.sha256()
                    for name in sorted(("W1", "W2", "b1", "b2", "columns", "mean", "sd")):
                        array = z[prefix + name]
                        digest.update(name.encode())
                        digest.update(str(array.shape).encode())
                        digest.update(str(array.dtype).encode())
                        digest.update(np.ascontiguousarray(array).tobytes())
                    check(digest.hexdigest() == run["fingerprints"][model_id], prefix + "model fingerprint")
                    if arm != "per_condition":
                        p = replay(z, prefix, z["test_scaled_" + feature][ci], training)
                        close(p, z["scaled_pred_" + arm][ci], prefix + "scaled replay")
                        check_metrics(metrics(y, p), run["scaled_metrics"][arm][ci], prefix + "scaled " + str(ci))
                feature = "noise_rms" if arm == "fixed_rms" else "noise_raw"
                p = replay(z, "noise_model_" + arm + "_", z["test_" + feature], z["train_" + feature])
                close(p, z["noise_pred_" + arm], arm + "noise replay")
                check_metrics(metrics(y, p), run["noise_metrics"][arm], arm + "noise metrics")
    for arm in config["arms"]:
        for metric in ("accuracy", "macro_f1"):
            for ci in range(nc):
                values = [r["metrics"][arm][ci][metric] for r in data["runs"]]
                check_summary(data["by_arm"][arm][metric][ci], values, f"{arm}/{metric}/{ci}")
            check_summary(data["controls"]["noise_metrics"][arm][metric],
                          [r["noise_metrics"][arm][metric] for r in data["runs"]], arm + metric + " noise")
            if arm != "per_condition":
                for ci in range(nc):
                    check_summary(data["controls"]["scaled_metrics"][arm][metric][ci],
                                  [r["scaled_metrics"][arm][ci][metric] for r in data["runs"]], arm + metric + " scaled")
    for arm in data["paired_contrasts"]:
        for metric in ("accuracy", "macro_f1"):
            differences = np.array([[r["metrics"][arm][ci][metric] - r["metrics"]["fixed_raw"][ci][metric]
                                     for ci in range(nc)] for r in data["runs"]])
            saved = data["paired_contrasts"][arm][metric]
            for ci in range(nc):
                check_summary(saved["by_condition"][ci], differences[:, ci], arm + metric + " paired")
            check_summary(saved["equal_condition_mean"], differences.mean(1), arm + metric + " overall paired")
    check(data["primary"] == data["paired_contrasts"]["fixed_rms"]["macro_f1"]["equal_condition_mean"], "primary comparison unchanged")
    return dict(status="passed" if not failures else "failed", checks=len(checks), failures=failures,
                results_sha256=sha(result_path), verifier_sha256=sha(Path(__file__)),
                scope="Saved model replay, train-only scaling, sample budgets, source/data hashes and descriptive statistics; not physical validation.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    directory = ROOT / ("docs/validation/robustness_stage1_smoke" if args.smoke else "data/robustness_stage1")
    report = verify(directory / "results.json")
    output = ROOT / "docs/validation" / ("robustness_stage1_smoke_verification.json" if args.smoke else "robustness_stage1_verification.json")
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return int(bool(report["failures"]))


if __name__ == "__main__":
    sys.exit(main())
