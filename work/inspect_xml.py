"""检查：注入 LorentzMaterial 后 ReadFromXML 是否识别为色散材料。"""
import os
import re
import tempfile

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OPENEMS_DIR = os.path.join(REPO, "work", "tools", "openEMS", "openEMS")
os.environ["OPENEMS_INSTALL_PATH"] = OPENEMS_DIR

from CSXCAD import ContinuousStructure
from openEMS import openEMS
from openEMS.physical_constants import C0

UNIT = 1e-3
CORE_R = 50.0
SHELL_R = 70.0
F0 = 6e9
F_STOP = 7.5e9

CSX = ContinuousStructure()
mesh = CSX.GetGrid()
mesh.SetDeltaUnit(UNIT)
half = 3.0 * SHELL_R
mesh.SetLines("x", [-half, 0.0, half])
mesh.SmoothMeshLines("x", C0 / F_STOP / UNIT / 15)
mesh.SetLines("y", mesh.GetLines("x"))
mesh.SetLines("z", mesh.GetLines("x"))
metal = CSX.AddMetal("core")
metal.AddSphere(priority=10, center=[0.0, 0.0, 0.0], radius=CORE_R)
pw = CSX.AddExcitation("plane_wave", exc_type=10, exc_val=[0.0, 0.0, 1.0])
pw.SetPropagationDir([1.0, 0.0, 0.0])
pw.SetFrequency(F0)
hw = 1.875 * SHELL_R
pw.AddBox([-hw, -hw, -hw], [hw, hw, hw])
FDTD = openEMS()
FDTD.SetGaussExcite(F0, 0.5 * (F_STOP - 4.5e9))
FDTD.SetBoundaryCond(["PML_8"] * 6)
FDTD.SetCSX(CSX)
nf = FDTD.CreateNF2FFBox()
print("nf2ff box:", nf.start, nf.stop)

p = os.path.join(tempfile.gettempdir(), "csx_inspect.xml")
CSX.Write2XML(p)
txt = open(p, encoding="utf-8").read()
tau = 1.0 / (2.0 * np.pi * 2.4e9)
ids = [int(m) for m in re.findall(r' ID="(\d+)"', txt)]
new_id = max(ids) + 1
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
    'EpsilonPlasmaFrequency_1="9.500000e+09" '
    'EpsilonRelaxTime_1="%.6e" '
    'EpsilonLorPoleFrequency_1="0.000000e+00" '
    'MuePlasmaFrequency_1="0.000000e+00" '
    'MueRelaxTime_1="0.000000e+00" />\n'
    '            <Weight Epsilon="1.000000e+00,1.000000e+00,'
    '1.000000e+00" Mue="1.000000e+00,1.000000e+00,1.000000e+00" '
    'Kappa="1.000000e+00,1.000000e+00,1.000000e+00" '
    'Sigma="1.000000e+00,1.000000e+00,1.000000e+00" />\n'
    '        </LorentzMaterial>\n'
) % (new_id, SHELL_R, tau)
txt = txt.replace("        <Excitation", block + "        <Excitation", 1)
open(p, "w", encoding="utf-8").write(txt)

print("--- XML 中的属性标签 ---")
print(re.findall(r"<(\w+Material) ID=\"\d+\" Name=", txt))

CSX2 = ContinuousStructure()
CSX2.ReadFromXML(p)
print("ReadFromXML OK, qty props =", CSX2.GetQtyProperties())
print("dir(CSX2) 方法:", [x for x in dir(CSX2) if "ropert" in x or "GetQty" in x])
