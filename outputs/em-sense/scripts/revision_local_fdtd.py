"""Targeted sensitivity of small RCS differences and a deep cancellation point."""
import json
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.fdtd2d import simulate_cylinder_rcs
F=6e9
def main():
    rows=[]
    configs=[dict(name="legacy",cells_per_lambda=45,nsteps=780,contour_margin=8),
             dict(name="longer_time",cells_per_lambda=45,nsteps=1560,contour_margin=8),
             dict(name="finer_and_long",cells_per_lambda=60,nsteps=2080,contour_margin=8),
             dict(name="contour_shift",cells_per_lambda=45,nsteps=1560,contour_margin=12)]
    for config in configs:
        kw={k:v for k,v in config.items() if k!="name"}
        row=dict(config=config,rcs_dbm={})
        for case in ("shell95","outer_pec","deep_null","empty"):
            extra=dict(radius=.1,pec=False)
            if case in ("shell95","deep_null"):
                fp,nu=(9.5,2.4) if case=="shell95" else (4.,8.)
                extra.update(plasma_omega_p=2*np.pi*fp*1e9,plasma_nu=2*np.pi*nu*1e9,
                             plasma_region="shell",plasma_core_radius=.05)
            elif case=="outer_pec":
                extra["pec"]=True
            start=time.time()
            res=simulate_cylinder_rcs(f_peak=F,freqs=(F,),**kw,**extra)
            idx=int(np.argmin(np.abs(res["phi_deg"]-180)))
            row["rcs_dbm"][case]=float(10*np.log10(res["sigma_fdtd"][F][idx]+1e-300))
            print(config["name"],case,row["rcs_dbm"][case],round(time.time()-start,1),flush=True)
        row["shell_minus_same_outer_pec_db"]=row["rcs_dbm"]["shell95"]-row["rcs_dbm"]["outer_pec"]
        row["null_above_empty_db"]=row["rcs_dbm"]["deep_null"]-row["rcs_dbm"]["empty"]
        rows.append(row)
    out=dict(f_inc_hz=F,core_radius_m=.05,outer_radius_m=.10,shell_thickness_m=.05,
             rows=rows,scope="Local sensitivity audit, not a rigorous error bound or full grid convergence proof.",
             conclusion="Do not report the former -0.38 dB difference or -28.7 dB.m null as resolved physical precision.")
    (ROOT/"docs/validation/local_fdtd_sensitivity.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
if __name__=="__main__": main()
