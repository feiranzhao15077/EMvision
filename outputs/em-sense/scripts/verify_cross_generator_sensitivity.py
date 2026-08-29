"""Independently replay the frozen cross-generator sensitivity appendix."""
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
    protocol = document["protocol"]
    checks, failures = [], []

    def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
    def check(ok, label):
        checks.append(label)
        if not ok: failures.append(label)
    def close(a, b, label):
        check(np.shape(a) == np.shape(b)
              and np.allclose(a, b, rtol=1e-10, atol=1e-12), label)
    def metrics(y, pred):
        cm = np.bincount(3*y + pred, minlength=9).reshape(3, 3)
        tp = np.diag(cm).astype(float); den = cm.sum(0) + cm.sum(1)
        f1 = np.divide(2*tp, den, out=np.zeros(3), where=den != 0)
        return dict(accuracy=float(np.mean(y == pred)), macro_f1=float(f1.mean()),
                    recall=(tp/cm.sum(1)).tolist(), confusion_matrix=cm.tolist())
    def check_metrics(y, pred, saved, label):
        for key, value in metrics(y, pred).items(): close(value, saved[key], label+key)
    def replay(model, train, test, label):
        cols = model["columns"]
        close(model["mean"], train[:, cols].mean(0), label+" mean")
        close(model["sd"], train[:, cols].std(0)+1e-12, label+" sd")
        return model["model"].predict((test[:, cols]-model["mean"])/model["sd"])
    def decomposition(saved_metrics, noise):
        f = saved_metrics["continuous_source_fixed"]["macro_f1"]
        c = saved_metrics["continuous_channel_adapted"]["macro_f1"]
        s = saved_metrics["sparse_channel_adapted"]["macro_f1"]
        o = saved_metrics["sparse_full_oracle"]["macro_f1"]
        base = max(protocol["chance_macro_f1"], noise["macro_f1"],
                   saved_metrics["permuted_continuous_source"]["macro_f1"])
        return dict(cross_channel_gap=c-f, generator_gap=s-c,
                    cross_parameter_gap=o-s, sparse_empirical_learnability=o-base,
                    conservative_baseline=base, total_oracle_minus_fixed=o-f)
    def check_summary(saved, values, label):
        values=np.asarray(values,float); mean=float(values.mean()); sd=float(values.std(ddof=1))
        crit={2:12.7062047364,6:2.5705818356}[len(values)]
        close(saved["raw_runs"], values, label+" runs"); close(saved["mean"],mean,label+" mean")
        close(saved["sample_sd"],sd,label+" sd")
        close(saved["ci95"],[mean-crit*sd/np.sqrt(len(values)),
                             mean+crit*sd/np.sqrt(len(values))],label+" ci")

    frozen = ROOT / "docs/validation/cross_generator_sensitivity_protocol.json"
    check(document["status"] == "complete", "complete")
    check(sha(frozen) == document["protocol_sha256"], "protocol hash")
    if document["mode"] == "frozen_full":
        check(protocol == json.loads(frozen.read_text(encoding="utf-8")), "frozen config")
    for name, digest in document["source_sha256"].items():
        check(sha(ROOT/name) == digest, "source "+name)
    check([r["seed"] for r in document["runs"]] == protocol["seeds"], "all seeds")
    run_values=[]
    for run in document["runs"]:
        seed=run["seed"]; data=ROOT/run["data_file"]; model_file=ROOT/run["model_file"]
        if data.resolve()!=path.parent.resolve()/f"seed_{seed}.npz" or model_file.resolve()!=path.parent.resolve()/f"seed_{seed}_models.joblib":
            raise ValueError("unexpected local paths")
        if sha(data)!=run["data_sha256"] or sha(model_file)!=run["model_sha256"]:
            raise ValueError("hash mismatch before deserialization")
        models=joblib.load(model_file); values={}
        with np.load(data,allow_pickle=False) as a:
            check(not np.array_equal(a["source__y"],a["source__permuted_y"]),"permutation")
            for name,sparse in protocol["configurations"].items():
                prefix=name+"__"; y=a[prefix+"test__y"]
                positions=a[prefix+"test__scatter_positions_fraction"]
                weights=a[prefix+"test__scatter_weights"]; active=a[prefix+"test__scatter_active"]
                fractions=np.asarray(sparse["radial_fractions"]); jitter=protocol["fixed_sparse_rules"]["radial_jitter_fraction"]
                for row,label in enumerate(y):
                    blades=int(label+2)
                    check(np.all(active[row,:blades]) and not np.any(active[row,blades:]),"active")
                    close(weights[row,:blades].mean(1),np.ones(blades),"weights")
                    check(np.all(np.abs(positions[row,:blades]-fractions)<=jitter+1e-12),"positions")
                training={
                    "continuous_source_fixed":a["source__continuous_raw_zero"],
                    "continuous_channel_adapted":a["source__continuous_raw"],
                    "sparse_channel_adapted":a[prefix+"train__sparse_raw"],
                    "sparse_full_oracle":a[prefix+"oracle__sparse_raw"],
                    "permuted_continuous_source":a["source__continuous_raw_zero"]}
                model_keys={arm:(prefix+arm if arm in ("sparse_channel_adapted","sparse_full_oracle") else arm)
                            for arm in protocol["arms"]}
                saved_metrics={}
                for arm in protocol["arms"]:
                    pred=replay(models[model_keys[arm]],training[arm],a[prefix+"test__sparse_raw"],arm)
                    close(pred,a[prefix+"pred__"+arm],"prediction")
                    saved_metrics[arm]=metrics(y,pred)
                    check_metrics(y,pred,run["configurations"][name]["metrics"][arm],"metric")
                noise_pred=replay(models["negative_noise"],a["source__noise_raw"],a[prefix+"test__noise_raw"],"noise")
                close(noise_pred,a[prefix+"noise_pred"],"noise prediction")
                noise_metric=metrics(y,noise_pred)
                check_metrics(y,noise_pred,run["configurations"][name]["noise_metric"],"noise metric")
                dec=decomposition(saved_metrics,noise_metric)
                for key,value in dec.items(): close(value,run["configurations"][name]["decomposition"][key],"decomposition")
                close(dec["cross_channel_gap"]+dec["generator_gap"]+dec["cross_parameter_gap"],dec["total_oracle_minus_fixed"],"identity")
                values[name]=dict(metrics=saved_metrics,noise_metric=noise_metric,decomposition=dec)
        run_values.append(values)
    for name in protocol["configurations"]:
        agg=document["aggregate"][name]
        for arm in protocol["arms"]:
            for metric in ("accuracy","macro_f1"):
                check_summary(agg["metrics"][arm][metric],[v[name]["metrics"][arm][metric] for v in run_values],"metric aggregate")
        for metric in ("accuracy","macro_f1"):
            check_summary(agg["noise_metric"][metric],[v[name]["noise_metric"][metric] for v in run_values],"noise aggregate")
        for key in run_values[0][name]["decomposition"]:
            vals=[v[name]["decomposition"][key] for v in run_values]
            check_summary(agg["decomposition"][key],vals,"decomposition aggregate")
        gaps=[v[name]["decomposition"]["generator_gap"] for v in run_values]
        check(agg["generator_gap_sign"]==dict(positive=sum(x>0 for x in gaps),zero=sum(x==0 for x in gaps),negative=sum(x<0 for x in gaps)),"sign counts")
    return dict(status="passed" if not failures else "failed",checks=len(checks),
                failures=failures,results_sha256=sha(path),verifier_sha256=sha(Path(__file__)),
                scope="Saved-model replay, train-only scaling, scatter rules, paired predictions, summaries, signs and hashes; simulation only.")


def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument("--smoke",action="store_true"); args=parser.parse_args()
    directory=ROOT/("docs/validation/cross_generator_sensitivity_smoke" if args.smoke else "data/cross_generator_sensitivity")
    with threadpool_limits(limits=1): report=verify(directory/"results.json")
    output=ROOT/"docs/validation"/("cross_generator_sensitivity_smoke_verification.json" if args.smoke else "cross_generator_sensitivity_verification.json")
    output.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8"); print(json.dumps(report,indent=2)); return int(bool(report["failures"]))


if __name__ == "__main__": sys.exit(main())
