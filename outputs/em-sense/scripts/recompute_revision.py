"""Recompute revision experiments; retain raw run summaries and source hashes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
LOG = ROOT / "docs/validation/revision_20260828"
LOG.mkdir(parents=True, exist_ok=True)
SCRIPTS = [
    "demo_recognition", "demo_recognition_robustness",
    "demo_sheath_microdoppler", "demo_time_varying_sheath",
    "demo_hr_profile", "demo_recognition_3d", "demo_hr_timevarying",
    "demo_fusion", "demo_statistics", "demo_layered_recognition",
    "demo_snr_matched_control", "demo_drone3d", "demo_drone3d_recognition",
    "revision_protocol_controls", "revision_cst_comparison",
]

# Explicit output ownership prevents parallel experiments from claiming each other's files.
OUTPUT_NAMES = {
 "demo_recognition":["recognition_dataset.npz","fig22_","fig23_","fig24_"],
 "demo_recognition_robustness":["fig25_"],
 "demo_sheath_microdoppler":["fig26_","fig27_"],
 "demo_time_varying_sheath":["time_varying_results.json","fig28_","fig29_"],
 "demo_hr_profile":["fig30_","fig31_"],
 "demo_recognition_3d":["recognition_surface.npz","recognition_surface_meta.json","fig32_"],
 "demo_hr_timevarying":["hr_timevarying_results.json","fig33_"],
 "demo_fusion":["fusion_results.json","fig35_"],
 "demo_statistics":["recognition_stats.json","fig36_"],
 "demo_layered_recognition":["layered_recognition_stats.json","fig39_"],
 "demo_snr_matched_control":["snr_matched_control.json","fig40_"],
 "demo_drone3d":["drone3d_rcs.json","fig42_","fig43_"],
 "demo_drone3d_recognition":["drone3d_recognition.json","drone3d_fluctuation.json","drone3d_floor_sensitivity.json","fig44_","fig45_","fig46_"],
 "revision_protocol_controls":["protocol_controls.json","fig50_"],
 "revision_cst_comparison":["cst_observation_audit.json","cst_po_crosscheck.json","cst_multi_freq_crosscheck.json","cst_stage2_crosscheck.json","cst_3d_recognition.json"],
}
def owned(name,path):
    return any(path.name.startswith(prefix) for prefix in OUTPUT_NAMES[name])

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def sources(name):
    paths = list((ROOT/"src").glob("*.py")) + list((ROOT/"scripts").glob("*.py"))
    return {str(p.relative_to(ROOT)).replace("\\", "/"): sha(p) for p in paths}
def products():
    paths = []
    for dirname in ("data", "figures", "docs/assets", "docs/validation"):
        paths.extend(p for p in (ROOT/dirname).glob("*") if p.is_file() and p.suffix in (".json",".npz",".png",".svg"))
    return {p: p.stat().st_mtime_ns for p in paths}
def one(name):
    from src import experiment_protocol as ep
    before = products()
    src = sources(name)
    start = time.time()
    sys.path.insert(0, str(ROOT/"scripts"))
    os.environ["EMVISION_FIG_DPI"] = "300"
    os.environ.setdefault("MPLCONFIGDIR", str(ROOT/".mplcache"))
    runpy.run_path(str(ROOT/"scripts"/(name+".py")), run_name="__main__")
    protocol = ep.metadata()
    if name == "revision_protocol_controls":
        protocol["split"] = "independent synthetic train/test populations"
        protocol["training"] = "fixed-model / per-condition / ablation / negative-control arms"
    if name == "revision_cst_comparison":
        protocol = {"analysis": "offline audit and PO quadrature only; no classification", "source_validation": "withdrawn"}
    # 3D experiments use a fixed equivalent RCS floor, not the 2D power reference.
    if name in ("demo_drone3d_recognition", "cst_3d_recognition"):
        protocol["noise_model"] = "fixed equivalent RCS floor; see noise_floor_dbsm"
        protocol.pop("noise_reference_power", None)
        protocol.pop("hrrp_reference_amplitude", None)
    changed = [p for p, mt in products().items() if before.get(p) != mt and owned(name,p)]
    for p in changed:
        if p.suffix == ".json":
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                data["revision_protocol"] = protocol
                data["revision_record"] = str((LOG/(name+".json")).relative_to(ROOT)).replace("\\","/")
                p.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    record = dict(script=name, status="complete", elapsed_s=time.time()-start,
                  runtime=dict(python=sys.version, numpy=__import__("numpy").__version__),
                  protocol=protocol, raw_summaries=ep.RECORDED_SUMMARIES,
                  sources=src, outputs={str(p.relative_to(ROOT)).replace("\\","/"):sha(p) for p in changed})
    (LOG/(name+".json")).write_text(json.dumps(record, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print("REVISION COMPLETE", name, "seconds", round(record["elapsed_s"], 1), flush=True)
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--one")
    ap.add_argument("--start", default=SCRIPTS[0])
    ap.add_argument("--stop", default=SCRIPTS[-1])
    args=ap.parse_args()
    if args.one:
        one(args.one)
        return
    for name in SCRIPTS[SCRIPTS.index(args.start):SCRIPTS.index(args.stop)+1]:
        print("START", name, flush=True)
        env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
        with (LOG/(name+".log")).open("w", encoding="utf-8") as log:
            result=subprocess.run([sys.executable,"-B","-X","utf8","-u",__file__,"--one",name],
                                  cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
        if result.returncode:
            print((LOG/(name+".log")).read_text(encoding="utf-8")[-6000:], flush=True)
            raise SystemExit(result.returncode)
        print("DONE", name, flush=True)
if __name__=="__main__":
    main()
