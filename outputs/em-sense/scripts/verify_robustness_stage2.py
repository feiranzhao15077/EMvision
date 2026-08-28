"""Verify only this project's locally generated stage-two model bundles.

Never use this script to load externally supplied joblib files: pickle-based
formats can execute code. Files are path-checked and hashed before loading.
"""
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
    d = json.loads(path.read_text(encoding="utf-8"))
    config = d["config"]
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    checks, failures = [], []

    def check(ok, label):
        checks.append(label)
        if not ok:
            failures.append(label)

    def close(a, b, label):
        check(np.shape(a) == np.shape(b) and np.allclose(a, b, rtol=1e-10, atol=1e-12), label)

    def metric(y, pred):
        cm = np.bincount(3*y + pred, minlength=9).reshape(3, 3)
        tp = np.diag(cm).astype(float)
        den = cm.sum(0) + cm.sum(1)
        f1 = np.divide(2*tp, den, out=np.zeros(3), where=den != 0)
        return dict(accuracy=float(np.mean(y == pred)), macro_f1=float(f1.mean()),
                    recall=(tp/cm.sum(1)).tolist(), confusion_matrix=cm.tolist())

    def check_metrics(y, pred, saved, label):
        for key, value in metric(y, pred).items():
            close(value, saved[key], label + " " + key)

    def check_summary(saved, values, label):
        values = np.asarray(values)
        n = len(values)
        mean, sd = float(values.mean()), float(values.std(ddof=1))
        critical = {2: 12.7062047364, 6: 2.5705818356}[n]
        close(saved["raw_runs"], values, label + " runs")
        close(saved["mean"], mean, label + " mean")
        close(saved["sample_sd"], sd, label + " SD")
        close(saved["ci95"], [mean-critical*sd/np.sqrt(n), mean+critical*sd/np.sqrt(n)], label + " CI")

    def replay(fitted, training, testing):
        cols, mu, sd = fitted["columns"], fitted["mean"], fitted["sd"]
        close(mu, training[:, cols].mean(0), "training-only mean")
        close(sd, training[:, cols].std(0)+1e-12, "training-only SD")
        return fitted["model"].predict((testing[:, cols]-mu)/sd)

    protocol = ROOT / "docs/validation/robustness_stage2_protocol.json"
    check(d["status"] == "complete", "completed")
    check(d["mode"] in ("frozen_full", "smoke"), "known mode")
    check(sha(protocol) == d["protocol_sha256"], "protocol hash")
    if d["mode"] == "frozen_full":
        check(config == json.loads(protocol.read_text()), "full config matches frozen protocol")
    for name, digest in d["source_sha256"].items():
        check(sha(ROOT / name) == digest, "source " + name)
    check([r["seed"] for r in d["runs"]] == config["seeds"], "all frozen seeds")
    domains, nc = list(config["test_domains"]), len(config["fp_ghz"])
    check(domains[0] == "in_distribution", "domain order")
    for run in d["runs"]:
        data_path, model_path = ROOT / run["data_file"], ROOT / run["model_file"]
        if (data_path.resolve() != path.parent.resolve()/f"seed_{run['seed']}.npz"
                or model_path.resolve() != path.parent.resolve()/f"seed_{run['seed']}_models.joblib"):
            raise ValueError("unexpected model/data path; refusing to load")
        if sha(data_path) != run["data_sha256"] or sha(model_path) != run["model_sha256"]:
            raise ValueError("model/data hash mismatch; refusing to load")
        check(True, "local data/model hashes checked before deserialization")
        models = joblib.load(model_path)
        with np.load(data_path, allow_pickle=False) as z:
            check(z["train__raw"].shape == (nc, 3*config["n_train_per_class"], 7), "training sample count")
            check(z["train__aug_raw"].shape == z["train__raw"][0].shape, "equal augmentation budget")
            low, high = config["augmentation_attenuation_db"]
            check(np.all((z["train__aug_attenuation_db"] >= low) & (z["train__aug_attenuation_db"] <= high)), "augmentation range")
            for domain in domains:
                prefix = "test__" + domain + "__"
                ranges = dict(config["train_ranges"], **config["test_domains"][domain])
                check(z[prefix+"raw"].shape == (nc, 3*config["n_test_per_class"], 7), "test sample count")
                close(np.bincount(z[prefix+"y"]), [config["n_test_per_class"]]*3, "balanced test labels")
                close(z[prefix+"latent"][:, 0]-2, z[prefix+"y"], "labels match blade metadata")
                check(not set(map(tuple, z["train__latent"])) & set(map(tuple, z[prefix+"latent"])), "no latent overlap")
                for key, column, factor in (("rotation_hz", 1, 1), ("length_m", 2, 1), ("beta_deg", 3, 180/np.pi)):
                    v = z[prefix+"latent"][:, column] * factor
                    check(np.all(v >= ranges[key][0]-1e-12) and np.all(v <= ranges[key][1]+1e-12), domain + " " + key)
                    train_v = z["train__latent"][:, column] * factor
                    check(np.all(train_v >= config["train_ranges"][key][0]-1e-12)
                          and np.all(train_v <= config["train_ranges"][key][1]+1e-12), "training range")
                    if key in config["test_domains"][domain]:
                        check(v.min() > train_v.max(), "held-out parameter does not overlap")
                close(z[prefix+"noise_raw"], z["test__in_distribution__noise_raw"], "paired domain noise")
                close(z[prefix+"latent"][:, 4:], z["test__in_distribution__latent"][:, 4:], "other latent parameters fixed")
            for kind in config["models"]:
                for arm in config["arms"]:
                    model_id = kind + "__" + arm
                    feature = "rms" if arm == "fixed_rms" else "raw"
                    training = z["train__aug_raw"] if arm == "fixed_augmented" else z["train__"+feature][0]
                    fitted = models[model_id]
                    expected_cols = config["retained_shape_features"] if arm == "fixed_shape" else np.arange(7)
                    close(fitted["columns"], expected_cols, "prespecified features")
                    for domain in domains:
                        prefix = "test__" + domain + "__"
                        for ci in range(nc):
                            pred = replay(fitted, training, z[prefix+feature][ci])
                            close(pred, z[f"pred__{model_id}__{domain}"][ci], "replayed predictions")
                            check_metrics(z[prefix+"y"], pred, run["metrics"][kind][arm][domain][ci], "metrics")
                    noise_arm = "fixed_raw" if arm == "fixed_augmented" else arm
                    fitted = models["noise__" + kind + "__" + noise_arm]
                    pred = replay(fitted, z["train__noise_"+feature], z["test__in_distribution__noise_"+feature])
                    close(pred, z["noise_pred__"+model_id], "noise prediction")
                    check_metrics(z["test__in_distribution__y"], pred, run["noise_metrics"][kind][arm], "noise metrics")
    for kind in config["models"]:
        for arm in config["arms"]:
            for m in ("accuracy", "macro_f1"):
                for domain in domains:
                    for ci in range(nc):
                        values = [r["metrics"][kind][arm][domain][ci][m] for r in d["runs"]]
                        check_summary(d["by_model"][kind][arm][domain][m][ci], values, "aggregate")
                check_summary(d["controls"][kind][arm][m], [r["noise_metrics"][kind][arm][m] for r in d["runs"]], "noise aggregate")
                if arm != "fixed_raw":
                    differences = np.array([[[r["metrics"][kind][arm][domain][ci][m]
                                             - r["metrics"][kind]["fixed_raw"][domain][ci][m]
                                             for ci in range(nc)] for domain in domains] for r in d["runs"]])
                    saved = d["paired_contrasts"][kind][arm][m]
                    for di, domain in enumerate(domains):
                        for ci in range(nc):
                            check_summary(saved["by_domain"][domain][ci], differences[:, di, ci], "paired domain")
                    check_summary(saved["heldout_supported"], differences[:, 1:, :4].mean(axis=(1, 2)), "paired heldout support")
    check(d["primary"] == d["paired_contrasts"]["mlp"]["fixed_augmented"]["macro_f1"]["heldout_supported"], "primary unchanged")
    return dict(status="passed" if not failures else "failed", checks=len(checks), failures=failures,
                results_sha256=sha(path), verifier_sha256=sha(Path(__file__)),
                scope="Local saved-model replay, parameter ranges, paired noise, train-only scaling, metrics and hashes; no measured/physical validation.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    directory = ROOT / ("docs/validation/robustness_stage2_smoke" if args.smoke else "data/robustness_stage2")
    with threadpool_limits(limits=1):
        report = verify(directory / "results.json")
    output = ROOT / "docs/validation" / ("robustness_stage2_smoke_verification.json" if args.smoke else "robustness_stage2_verification.json")
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return int(bool(report["failures"]))


if __name__ == "__main__":
    sys.exit(main())
