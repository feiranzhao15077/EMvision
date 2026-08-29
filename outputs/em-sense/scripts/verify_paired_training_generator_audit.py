"""Replay paired-training audit models and summaries from saved artifacts."""
import hashlib, json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parents[1]/"work/tools/robustness-python")); sys.path.insert(0,str(ROOT))
import joblib, numpy as np
from src.robustness_diagnostics import classification_metrics
from src.robustness_generalization import predict_baseline

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    protocol_path=ROOT/"docs/validation/paired_training_generator_audit_protocol.json"
    source_path=ROOT/"data/cross_generator/results.json"
    result_path=ROOT/"data/paired_training_generator_audit/results.json"
    p=json.loads(protocol_path.read_text(encoding="utf-8")); s=json.loads(source_path.read_text(encoding="utf-8")); r=json.loads(result_path.read_text(encoding="utf-8"))
    failures=[]; checks=0
    def check(ok,label):
        nonlocal checks; checks+=1
        if not ok: failures.append(label)
    check(r["status"]=="complete","complete"); check(r["protocol_sha256"]==sha(protocol_path),"protocol hash"); check(r["source_results_sha256"]==sha(source_path)==p["source_results_sha256"],"source hash")
    condition=s["config"]["fp_ghz"].index(p["condition_ghz"]); domain=p["domain"]
    replayed={kind:[] for kind in p["models"]}
    for saved,source_run in zip(r["runs"],s["runs"]):
        check(saved["seed"]==source_run["seed"],"seed")
        data_path=ROOT/source_run["data_file"]; model_path=ROOT/saved["model_file"]; pred_path=ROOT/saved["prediction_file"]
        check(sha(model_path)==saved["model_sha256"],"model hash"); check(sha(pred_path)==saved["prediction_sha256"],"prediction hash")
        models=joblib.load(model_path)
        with np.load(data_path,allow_pickle=False) as data, np.load(pred_path,allow_pickle=False) as pred:
            x=data[f"test__{domain}__sparse_raw"][condition]; y=data[f"test__{domain}__y"]
            for kind in p["models"]:
                got=predict_baseline(models[kind],x); check(np.array_equal(got,pred[kind]),"prediction replay")
                score=classification_metrics(y,got)["macro_f1"]
                cont=saved["metrics"][kind]["continuous_channel_adapted"]["macro_f1"]
                gap=score-cont; replayed[kind].append(gap); check(np.isclose(gap,saved["metrics"][kind]["paired_generator_gap"]),"gap")
    for kind,values in replayed.items():
        agg=r["aggregate"][kind]["paired_generator_gap"]; values=np.asarray(values); mean=values.mean(); sd=values.std(ddof=1); t=2.5705818356
        check(np.allclose(agg["raw_runs"],values),"runs"); check(np.isclose(agg["mean"],mean),"mean"); check(np.isclose(agg["sample_sd"],sd),"sd"); check(np.allclose(agg["ci95"],[mean-t*sd/np.sqrt(6),mean+t*sd/np.sqrt(6)]),"ci")
    report=dict(status="passed" if not failures else "failed",checks=checks,failures=failures,results_sha256=sha(result_path),verifier_sha256=sha(Path(__file__)),scope="Saved-model replay, artifact hashes, paired gaps and summaries; simulation only.")
    out=ROOT/"docs/validation/paired_training_generator_audit_verification.json"; out.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8"); print(json.dumps(report,indent=2)); raise SystemExit(bool(failures))
if __name__=="__main__": main()
