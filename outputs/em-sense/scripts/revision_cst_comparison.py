"""Fail-closed audit of archived CST angle scans; no new CST simulation."""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.mesh_io import read_stl, rotate_z
from src.po3d import po_backscatter_sigma
VD=ROOT/"docs/validation"
REASON=("Native extraction samples observation phi on one Farfields/[pw] result. "
        "A monostatic incidence/receive pairing for each target yaw is not recorded. "
        "Rolling phi by 180 degrees does not establish a monostatic yaw sweep. "
        "The old comparison also used incorrect PO quadrature; classification used mismatched size/frequency.")
def main():
    stl=ROOT/"cst_work/drone3d_sim_mesh_s25.stl"
    v,f=read_stl(stl)
    # Useful solver-independent diagnostic at exactly the exported geometry/frequency.
    diagnostics=[]
    for yaw in (0,40,90,180,270):
        values={}
        for n in (16,32,64):
            sigma=po_backscatter_sigma(rotate_z(v,yaw),f,2*np.pi*10.01e9/299792458,
                khat=np.array([1.,0,0]),e0=np.array([0.,0,1.]),subdiv=n)
            values[str(n)]=float(10*np.log10(sigma+1e-30))
        diagnostics.append(dict(yaw_deg=yaw,po_dbsm=values,delta_64_minus_32_db=values["64"]-values["32"]))
    audit=dict(status="withdrawn_as_monostatic_validation",reason=REASON,
        no_new_solver_run=True,stl_sha256=hashlib.sha256(stl.read_bytes()).hexdigest(),
        geometry=dict(stl="cst_work/drone3d_sim_mesh_s25.stl",faces=len(f),bbox_extent_m=np.ptp(v,axis=0).tolist()),
        carrier_hz=10.01e9,corrected_po_quadrature_diagnostic=diagnostics,
        required_replacement=["per-yaw incident k and polarization", "per-yaw backscatter observation = -k",
                              "same STL hash, scale, carrier", "native units and successful solve provenance"],
        extraction_evidence="scripts/cst_native_rcs_getlist.py: FarfieldPlot.Vary(phi), AddListEvaluationPoint(90,phi), same [pw] tree",
        interpretation="Raw native observations remain available; no MAE or classification robustness claim from these scans.")
    (VD/"cst_observation_audit.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    for name in ("cst_po_crosscheck","cst_multi_freq_crosscheck","cst_stage2_crosscheck","cst_3d_recognition"):
        p=VD/(name+".json")
        old=json.loads(p.read_text(encoding="utf-8"))
        if "legacy_unvalidated_result" in old: old=old["legacy_unvalidated_result"]
        p.write_text(json.dumps(dict(status=audit["status"],reason=REASON,
                    replacement_audit="cst_observation_audit.json",legacy_unvalidated_result=old),
                    ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("CST claims withdrawn pending correct monostatic observations.")
    print("Same-STL PO convergence:",diagnostics)
if __name__=="__main__": main()
