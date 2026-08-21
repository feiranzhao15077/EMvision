"""冒烟：XML 注入 Lorentz(Drude) 材料 + ReadFromXML + 引擎运行。"""
import os
import re
import sys
import tempfile

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OPENEMS_DIR = os.path.join(REPO, "work", "tools", "openEMS", "openEMS")
os.environ["OPENEMS_INSTALL_PATH"] = OPENEMS_DIR
sys.path.insert(0, os.path.join(REPO, "outputs", "em-sense"))

from CSXCAD import ContinuousStructure
from openEMS import openEMS
from openEMS.physical_constants import C0, Z0
from openEMS.ports import UI_data
from openEMS.nf2ff import nf2ff as NF2FF

UNIT = 1e-3
CORE_R = 50.0      # mm
SHELL_R = 70.0     # mm
F0 = 6.0e9
F_START, F_STOP = 4.5e9, 7.5e9
RES = 15
FP_LIST = (0.0, 9.5)  # GHz
NU_GHz = 2.4


def build_and_run(fp_ghz, sim_dir):
    CSX = ContinuousStructure()
    mesh = CSX.GetGrid()
    mesh.SetDeltaUnit(UNIT)
    half = 3.0 * SHELL_R
    mesh.SetLines("x", [-half, 0.0, half])
    mesh.SmoothMeshLines("x", C0 / F_STOP / UNIT / RES)
    mesh.SetLines("y", mesh.GetLines("x"))
    mesh.SetLines("z", mesh.GetLines("x"))

    metal = CSX.AddMetal("core")
    metal.AddSphere(priority=10, center=[0.0, 0.0, 0.0], radius=CORE_R)

    pw = CSX.AddExcitation("plane_wave", exc_type=10,
                           exc_val=[0.0, 0.0, 1.0])
    pw.SetPropagationDir([1.0, 0.0, 0.0])
    pw.SetFrequency(F0)
    hw = 1.875 * SHELL_R
    pw.AddBox([-hw, -hw, -hw], [hw, hw, hw])

    FDTD = openEMS(EndCriteria=1e-5, TimeStepFactor=0.2)
    FDTD.SetGaussExcite(F0, 0.5 * (F_STOP - F_START))
    FDTD.SetBoundaryCond(["PML_8"] * 6)
    FDTD.SetCSX(CSX)
    nf = FDTD.CreateNF2FFBox()
    print("nf2ff box start/stop:", nf.start, nf.stop)

    xml_path = os.path.join(sim_dir, "csx.xml")
    CSX.Write2XML(xml_path)
    txt = open(xml_path, encoding="utf-8").read()

    # 注入 Lorentz(Drude) 材料：外球 r=SHELL_R, priority 5（低于 PEC 核 10）
    tau = 1.0 / (2.0 * np.pi * NU_GHz * 1e9)
    ids = [int(m) for m in re.findall(r' ID="(\d+)"', txt)]
    new_id = max(ids) + 1 if ids else 0
    block = (
        '        <LorentzMaterial ID="%d" Name="plasma" Isotropy="1">\n'
        '            <FillColor R="41" G="35" B="190" a="123" />\n'
        '            <EdgeColor R="41" G="35" B="190" a="123" />\n'
        '            <Primitives>\n'
        '                <Sphere Priority="5" Radius="%.6e">\n'
        '                    <Center X="0.000000e+00" Y="0.000000e+00" '
        'Z="0.000000e+00" />\n'
        '                </Sphere>\n'
        '            </Primitives>\n'
        '            <Property Epsilon="1.000000e+00,1.000000e+00,'
        '1.000000e+00" Mue="1.000000e+00,1.000000e+00,1.000000e+00" '
        'Kappa="0.000000e+00,0.000000e+00,0.000000e+00" '
        'Sigma="0.000000e+00,0.000000e+00,0.000000e+00" '
        'EpsilonPlasmaFrequency_1="%.6e" '
        'EpsilonRelaxTime_1="%.6e" '
        'EpsilonLorPoleFrequency_1="0.000000e+00" '
        'MuePlasmaFrequency_1="0.000000e+00" '
        'MueRelaxTime_1="%.6e" />\n'
        '            <Weight Epsilon="1.000000e+00,1.000000e+00,'
        '1.000000e+00" Mue="1.000000e+00,1.000000e+00,1.000000e+00" '
        'Kappa="1.000000e+00,1.000000e+00,1.000000e+00" '
        'Sigma="1.000000e+00,1.000000e+00,1.000000e+00" />\n'
        '        </LorentzMaterial>\n'
    ) % (new_id, SHELL_R, fp_ghz * 1e9, tau, tau)
    txt = txt.replace("        <Excitation",
                      block + "        <Excitation", 1)
    open(xml_path, "w", encoding="utf-8").write(txt)

    CSX2 = ContinuousStructure()
    CSX2.ReadFromXML(xml_path)

    FDTD.SetCSX(CSX2)
    FDTD.Run(sim_dir, cleanup=True)

    freqs = np.array([F0])
    ef = UI_data("et", sim_dir, freq=freqs)
    E_dir = np.array([0.0, 0.0, 1.0])
    Pin = 0.5 * np.linalg.norm(E_dir) ** 2 / Z0 * \
        np.abs(np.array(ef.ui_f_val[0])) ** 2
    nres = nf.CalcNF2FF(sim_dir, freqs, 90.0, 180.0,
                        outfile="back.h5")
    sigma = 4.0 * np.pi / Pin[0] * nres.P_rad[0][0][0]
    return sigma


def main():
    for fp in FP_LIST:
        sim_dir = os.path.join(tempfile.gettempdir(),
                               "EMVision_smoke_fp%g" % fp)
        os.makedirs(sim_dir, exist_ok=True)
        sigma = build_and_run(fp, sim_dir)
        pi_a2 = np.pi * (SHELL_R * UNIT) ** 2
        print("fp=%5.1f GHz  sigma=%.4f m^2  sigma/(pi*R_out^2)=%.4f"
              % (fp, sigma, sigma / pi_a2))


if __name__ == "__main__":
    main()
