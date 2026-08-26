# -*- coding: utf-8 -*-
"""原生 RCS 提取（终版，已验证）：
会话内 run_solver -> SelectTreeItem -> FarfieldPlot(rcs, polar, theta=90, step=10)
-> AddListEvaluationPoint x36 -> CalculateList -> GetList("spherical abs")。
"""

import io
import json
import os
import sys
import time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from cst.interface import DesignEnvironment

CST_WORK = r"D:\cst_work"
FREQS = [6.0, 8.0, 10.01, 12.0, 14.0]
TREES = {
    6.0: r"Farfields\6 [pw]",
    8.0: r"Farfields\8 [pw]",
    10.01: r"Farfields\farfield (f=10.01) [pw]",
    12.0: r"Farfields\12 [pw]",
    14.0: r"Farfields\14 [pw]",
}
OUT_JSON = os.path.join(CST_WORK, "native_rcs_getlist.json")
TIMEOUT_S = 1200


def fstr(f):
    s = ("%.4f" % f).rstrip("0").rstrip(".")
    return "10.01" if f == 10.01 else s


def extract(m3d, f):
    m3d.run_solver()
    deadline = time.time() + TIMEOUT_S
    while m3d.is_solver_running() and time.time() < deadline:
        time.sleep(3)
    m3d.SelectTreeItem(TREES[f])
    fp = m3d.FarfieldPlot
    fp.Reset()
    fp.SetPlotMode("rcs")
    fp.Plottype("polar")
    fp.Vary("phi")
    fp.Theta(90)
    fp.Step(10)
    fp.SetFrequency(fstr(f))
    fp.SetScaleLinear(False)
    fp.UseFarfieldApproximation(True)
    fp.Origin("bbox")
    fp.Plot()
    for k in range(36):
        fp.AddListEvaluationPoint(90, 10 * k, 0, "spherical", "", 0)
    fp.CalculateList("")
    vals = fp.GetList("spherical abs")
    return [float(v) for v in vals]


def main():
    try:
        de = DesignEnvironment.connect_to_any()
        print("connected to running CST")
    except Exception:
        de = DesignEnvironment.new()
        print("started new CST")
    de.set_quiet_mode(False)
    results = {}
    try:
        for f in FREQS:
            fkey = fstr(f)
            cst = os.path.join(CST_WORK, "rcs_f%s.cst" % fkey)
            proj = None
            try:
                try:
                    proj = de.open_project(cst)
                except Exception:
                    proj = de.get_open_project(cst)
                    print("freq %s: reuse open project" % fkey)
                vals = extract(proj.model3d, f)
                results[fkey] = {
                    "freq_ghz": f,
                    "phi_deg": list(range(0, 360, 10)),
                    "rcs_db": [round(v, 6) for v in vals],
                }
                print("freq %s OK: %s" % (fkey, [round(v, 2) for v in vals]))
            except Exception as e:
                print("freq %s ERROR: %s: %s" % (fkey, type(e).__name__, e))
            finally:
                if proj is not None:
                    try:
                        proj.close()
                    except Exception:
                        pass
    finally:
        try:
            de.close()
        except Exception:
            pass
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(results, fh, ensure_ascii=False, indent=2)
    print("saved", OUT_JSON)
    print("ALL DONE")


if __name__ == "__main__":
    main()
