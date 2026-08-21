"""隔离测试：纯 Drude 平板（无 PEC 核）的稳定性。"""
import os
import re
import sys
import tempfile

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OPENEMS_DIR = os.path.join(REPO, "work", "tools", "openEMS", "openEMS")
os.environ["OPENEMS_INSTALL_PATH"] = OPENEMS_DIR

from CSXCAD import ContinuousStructure
from openEMS import openEMS
from openEMS.physical_constants import C0

UNIT = 1e-3
F0 = 6.0e9
F_START, F_STOP = 4.5e9, 7.5e9
RES = 15


def build_xml(fp_ghz, nu_ghz, sim_dir, tag, res=RES, mue_fp=None,
              ts_factor=1.0, ts_method=3):
    CSX = ContinuousStructure()
    mesh = CSX.GetGrid()
    mesh.SetDeltaUnit(UNIT)
    half = 90.0
    mesh.SetLines("x", [-half, 0.0, half])
    mesh.SmoothMeshLines("x", C0 / F_STOP / UNIT / res)
    mesh.SetLines("y", mesh.GetLines("x"))
    mesh.SetLines("z", mesh.GetLines("x"))

    pw = CSX.AddExcitation("plane_wave", exc_type=10,
                           exc_val=[0.0, 0.0, 1.0])
    pw.SetPropagationDir([1.0, 0.0, 0.0])
    pw.SetFrequency(F0)
    pw.AddBox([-45.0, -45.0, -45.0], [45.0, 45.0, 45.0])

    FDTD = openEMS(EndCriteria=1e-8, TimeStepFactor=ts_factor,
                   TimeStepMethod=ts_method)
    FDTD.SetGaussExcite(F0, 0.5 * (F_STOP - F_START))
    FDTD.SetBoundaryCond(["PML_8"] * 6)
    FDTD.SetCSX(CSX)
    nf = FDTD.CreateNF2FFBox()

    p = os.path.join(sim_dir, "%s.xml" % tag)
    CSX.Write2XML(p)
    txt = open(p, encoding="utf-8").read()
    tau = 1.0 / (2.0 * np.pi * nu_ghz * 1e9)
    ids = [int(m) for m in re.findall(r' ID="(\d+)"', txt)]
    new_id = max(ids) + 1
    block = (
        '        <LorentzMaterial ID="%d" Name="plasma" Isotropy="1">\n'
        '            <FillColor R="41" G="35" B="190" a="123" />\n'
        '            <EdgeColor R="41" G="35" B="190" a="123" />\n'
        '            <Primitives>\n'
        '                <Box Priority="5">\n'
        '                    <P1 X="-30.000000e+00" Y="-90.000000e+00" '
        'Z="-90.000000e+00" />\n'
        '                    <P2 X="30.000000e+00" Y="90.000000e+00" '
        'Z="90.000000e+00" />\n'
        '                </Box>\n'
        '            </Primitives>\n'
        '            <Property Epsilon="1.000000e+00,1.000000e+00,'
        '1.000000e+00" Mue="1.000000e+00,1.000000e+00,1.000000e+00" '
        'Kappa="0.000000e+00,0.000000e+00,0.000000e+00" '
        'Sigma="0.000000e+00,0.000000e+00,0.000000e+00" '
        'EpsilonPlasmaFrequency_1="%.6e" '
        'EpsilonRelaxTime_1="%.6e" '
        'EpsilonLorPoleFrequency_1="0.000000e+00" '
        'MuePlasmaFrequency_1="%.6e" '
        'MueRelaxTime_1="%.6e" />\n'
        '            <Weight Epsilon="1.000000e+00,1.000000e+00,'
        '1.000000e+00" Mue="1.000000e+00,1.000000e+00,1.000000e+00" '
        'Kappa="1.000000e+00,1.000000e+00,1.000000e+00" '
        'Sigma="1.000000e+00,1.000000e+00,1.000000e+00" />\n'
        '        </LorentzMaterial>\n'
    ) % (new_id, fp_ghz * 1e9, tau,
         (mue_fp if mue_fp is not None else 0.0) * 1e9, tau)
    txt = txt.replace("        <Excitation", block + "        <Excitation", 1)
    open(p, "w", encoding="utf-8").write(txt)
    return p, FDTD


def main():
    # (fp_GHz, nu_GHz, tag, res)
    configs = [
        (9.5, 2.4, "I_fp9.5_tsf0.2", 15, None, 0.2, 3),
        (9.5, 2.4, "J_fp9.5_tsf0.1", 15, None, 0.1, 3),
        (9.5, 2.4, "K_fp9.5_tsf0.05", 15, None, 0.05, 3),
        (9.5, 2.4, "L_fp9.5_tsm1", 15, None, 1.0, 1),
    ]
    for fp, nu, tag, res, mue_fp, tsf, tsm in configs:
        sim_dir = os.path.join(tempfile.gettempdir(), "EMVision_%s" % tag)
        os.makedirs(sim_dir, exist_ok=True)
        p, FDTD = build_xml(fp, nu, sim_dir, tag, res=res, mue_fp=mue_fp,
                            ts_factor=tsf, ts_method=tsm)
        CSX2 = ContinuousStructure()
        CSX2.ReadFromXML(p)
        FDTD.SetCSX(CSX2)
        print("== %s: fp=%.1f GHz nu=%.3f GHz ==" % (tag, fp, nu),
              flush=True)
        FDTD.Run(sim_dir, cleanup=True)
        print("run done", flush=True)


if __name__ == "__main__":
    main()
