"""临时：生成带 nf2ff 的 CSX XML，观察结构（等离子体冒烟测试用）。"""
import os
import sys
import tempfile

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OPENEMS_DIR = os.path.join(REPO, "work", "tools", "openEMS", "openEMS")
os.environ["OPENEMS_INSTALL_PATH"] = OPENEMS_DIR
sys.path.insert(0, os.path.join(REPO, "outputs", "em-sense"))

from CSXCAD import ContinuousStructure
from openEMS import openEMS
from openEMS.physical_constants import C0

unit = 1e-3
CSX = ContinuousStructure()
FDTD = openEMS()
FDTD.SetCSX(CSX)
mesh = CSX.GetGrid()
mesh.SetDeltaUnit(unit)
half = 600.0
mesh.SetLines("x", [-half, 0.0, half])
mesh.SmoothMeshLines("x", C0 / 1e9 / unit / 20)
mesh.SetLines("y", mesh.GetLines("x"))
mesh.SetLines("z", mesh.GetLines("x"))

metal = CSX.AddMetal("sphere")
metal.AddSphere(priority=10, center=[0.0, 0.0, 0.0], radius=200.0)

pw = CSX.AddExcitation("plane_wave", exc_type=10, exc_val=[0.0, 0.0, 1.0])
pw.SetPropagationDir([1.0, 0.0, 0.0])
pw.SetFrequency(500e6)
pw.AddBox([-375.0, -375.0, -375.0], [375.0, 375.0, 375.0])

nf2ff = FDTD.CreateNF2FFBox()

out = os.path.join(tempfile.gettempdir(), "csx_struct.xml")
CSX.Write2XML(out)
txt = open(out, encoding="utf-8").read()
print(txt)
