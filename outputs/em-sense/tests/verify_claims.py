"""Validate current claim provenance and protocol; no hardcoded favorable accuracies."""
import ast
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.experiment_protocol import PROTOCOL_VERSION, mean_ci95
CHECKS: list[dict[str, object]] = []
def check(name,ok,detail=""):
    CHECKS.append(dict(name=name,passed=bool(ok),detail=detail))
def read(path): return json.loads((ROOT/path).read_text(encoding="utf-8"))
def sha(path): return hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
def at(d,path):
    for key in path: d=d[key]
    return d
def main():
    paper=(ROOT/"docs/论文初稿-EMVision-2026-08-24.md").read_text(encoding="utf-8")
    supplementary="\n".join(p.read_text(encoding="utf-8") for p in (ROOT/"docs/supplementary").rglob("*.md"))
    revision_log="\n".join(p.read_text(encoding="utf-8") for p in (ROOT/"docs").glob("revision_log*.md"))
    manuscript_corpus=paper+"\n"+supplementary+"\n"+revision_log
    evidence=(ROOT/"docs/证据链核对表.md").read_text(encoding="utf-8")
    claims=read("docs/validation/revision_claims.json")["claims"]
    for key,item in claims.items():
        d=read(item["source"]);m=at(d,item["mean_path"]);s=at(d,item["sd_path"])
        rendered=f'{item["scale"]*m:.{item["digits"]}f}±{item["scale"]*s:.{item["digits"]}f}{item["suffix"]}'
        check("claim "+key,item["rendered"]==rendered and rendered in evidence and rendered in manuscript_corpus)
        check("claim source hash "+key,sha(item["source"])==item["source_sha256"])
        # Every pair must have an actual run-level calculation, not just a cached mean.
        record=read(d["revision_record"])
        matching=[v for v in record["raw_summaries"]
                  if np.isclose(v["mean"],m,atol=1e-12) and np.isclose(v["sample_sd"],s,atol=1e-12)]
        check("raw-run support "+key,bool(matching))
    records=ROOT/"docs/validation/revision_20260828"
    expected=("demo_recognition","demo_recognition_robustness","demo_sheath_microdoppler",
      "demo_time_varying_sheath","demo_hr_profile","demo_recognition_3d","demo_hr_timevarying",
      "demo_fusion","demo_statistics","demo_layered_recognition","demo_snr_matched_control",
      "demo_drone3d","demo_drone3d_recognition","revision_protocol_controls","revision_cst_comparison")
    for name in expected:
        p=records/(name+".json")
        if not p.exists():
            check("record "+name,False);continue
        record=json.loads(p.read_text(encoding="utf-8"))
        check("record "+name,record["status"]=="complete" and bool(record["sources"]))
        for j,v in enumerate(record["raw_summaries"]):
            raw=np.asarray(v["values"],float)
            check("sample statistics "+name+str(j),len(raw)==v["n"] and
                  np.isclose(raw.mean(),v["mean"],atol=1e-12) and
                  np.isclose(raw.std(ddof=1),v["sample_sd"],atol=1e-12))
        # Data and arrays must exactly match the recorded outputs. Figures may have
        # a separately documented cache-driven redraw, audited below.
        for path,digest in record["outputs"].items():
            if Path(path).suffix in (".json",".npz"):
                check("data hash "+path,sha(path)==digest)
    d=read("data/protocol_controls.json")
    for arm in ("fixed_model","per_condition","without_absolute_envelope"):
        for fp,v in d[arm].items():
            raw=np.array(v["raw_runs"])
            check("control raw "+arm+fp,np.all((raw>=0)&(raw<=1)) and len(raw)==len(d["seeds"])
                  and np.isclose(raw.mean(),v["mean"]) and np.isclose(raw.std(ddof=1),v["sample_sd"]))
            check("control CI "+arm+fp,np.allclose(v["ci95"],mean_ci95(raw.mean(),raw.std(ddof=1),len(raw))))
    check("independent seeds",set(d["train_seed"]).isdisjoint(d["test_seed"]))
    for arm in ("noise_only","shuffled_train_labels"):
        v=d[arm];raw=np.array(v["raw_runs"])
        check("negative-control recorded "+arm,len(raw)==6 and np.isclose(raw.mean(),v["mean"]))
        # No enforced chance threshold: negative outcomes remain visible and cannot be tuned away.
    m=read("data/snr_matched_control.json")
    for i,fp in enumerate(m["fp_ghz"]):
        a=np.array(m["raw_runs"]["sheath"][str(fp)]);b=np.array(m["raw_runs"]["matched"][str(fp)])
        delta=a-b
        check("paired CI "+str(fp),np.allclose(m["pairwise_diff_ci95"][i],
              mean_ci95(delta.mean(),delta.std(ddof=1),len(delta))))
    with np.load(ROOT/"data/recognition_surface.npz") as surface:
        check("surface protocol",str(surface["protocol_version"])==PROTOCOL_VERSION)
        check("surface finite",np.isfinite(surface["acc"]).all())
    for name in ("cst_po_crosscheck","cst_multi_freq_crosscheck","cst_stage2_crosscheck","cst_3d_recognition"):
        c=read("docs/validation/"+name+".json")
        check("withdrawn "+name,c["status"]=="withdrawn_as_monostatic_validation" and "legacy_unvalidated_result" in c)
    loc=read("docs/validation/local_fdtd_sensitivity.json")
    check("shell thickness",np.isclose(loc["outer_radius_m"]-loc["core_radius_m"],loc["shell_thickness_m"]))
    check("local sensitivity complete",len(loc["rows"])==4 and all(len(v["rcs_dbm"])==4 for v in loc["rows"]))
    tests=read("docs/validation/test_results.json")
    discovered=sum(sum(isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name.startswith("test_")
                       for n in ast.parse(p.read_text(encoding="utf-8")).body)
                   for p in (ROOT/"tests").glob("test_*.py"))
    check("complete test discovery",tests["failed"]==0 and tests["passed"]==discovered and tests["selected"]==[])
    for path,digest in tests["source_sha256"].items():
        if path.startswith(("src/","tests/")) and not path.endswith("verify_claims.py"):
            check("tested source "+path,sha(path)==digest)
    manifest=read("paper_figures/revision_manifest.json")
    for entry in manifest["figures"]:
        for path,digest in entry["source_sha256"].items():
            check("figure source "+entry["name"]+path,sha(path)==digest)
        for ext in (".png",".svg",".pdf"):
            path=ROOT/"paper_figures"/(entry["name"]+ext)
            check("figure export "+path.name,path.exists() and path.stat().st_size>1000)
        check("editable SVG "+entry["name"],"<text" in (ROOT/"paper_figures"/(entry["name"]+".svg")).read_text(encoding="utf-8"))
    for phrase in ("假设的外置平面等离子体层","固定模型","不证明两协议等价","撤回旧多频/极化误差表","局部检查不构成严格误差界"):
        check("manuscript boundary "+phrase,phrase in manuscript_corpus)
    reinforcement = {
        "data/dual_estimand/results.json": "complete",
        "data/leave_one_generator/results.json": "complete",
        "data/channel_operator_matrix/results.json": "complete",
        "data/pairing_ablation/results.json": "complete",
        "data/feature_group_ablation/results.json": "complete",
        "data/svm_factorial/results.json": "complete",
    }
    for path, status in reinforcement.items():
        payload = read(path)
        check("reinforcement result " + path, payload.get("status") == status)
    for path in ("docs/研究推进-创新补强证据汇总-2026-08-31.md", "docs/论文修订-创新补强插入稿-2026-08-31.md"):
        check("reinforcement document " + path, (ROOT / path).is_file())
    report=dict(passed=sum(x["passed"] for x in CHECKS),failed=sum(not x["passed"] for x in CHECKS),checks=CHECKS,
                scope="provenance and protocol consistency; not physical validation")
    (ROOT/"docs/validation/claim_verification.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    for item in CHECKS:
        if not item["passed"]:print("FAIL",item["name"],item["detail"])
    print("CLAIMS passed=%d failed=%d"%(report["passed"],report["failed"]))
    return bool(report["failed"])
if __name__=="__main__":raise SystemExit(main())
