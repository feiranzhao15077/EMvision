"""Read exported STL and integrate fixed-orientation monostatic PO sequences."""
import struct
import numpy as np
from .po3d import po_backscatter_sigma
C_LIGHT=299792458.0
SUBDIV=32
YAW=np.arange(0,360,10)

def read_stl(path):
    with open(path, "rb") as fh:
        head = fh.read(128)
    if not (head.lstrip().startswith(b"solid") and b"facet" in head):
        with open(path, "rb") as fh:
            fh.read(80)
            (n,) = struct.unpack("<I", fh.read(4))
            verts = np.empty((3 * n, 3), dtype=float)
            for i in range(n):
                vals = struct.unpack("<12fH", fh.read(50))
                verts[3 * i:3 * i + 3] = np.asarray(vals[3:12],
                                                    dtype=float).reshape(3, 3)
            return verts, np.arange(3 * n).reshape(n, 3)
    verts, cur = [], []
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            s = line.strip()
            if s.startswith("vertex"):
                cur.append([float(x) for x in s.split()[1:4]])
                if len(cur) == 3:
                    verts.extend(cur)
                    cur = []
    verts = np.asarray(verts, dtype=float)
    return verts, np.arange(len(verts)).reshape(-1, 3)


def rotate_z(verts, yaw_deg):
    yaw = np.deg2rad(yaw_deg)
    rz = np.array([[np.cos(yaw), -np.sin(yaw), 0],
                   [np.sin(yaw), np.cos(yaw), 0], [0, 0, 1]])
    return verts @ rz.T


def po_seq(verts, faces, freq, khat, e0):
    k = 2.0 * np.pi * freq * 1e9 / C_LIGHT
    out = []
    for yaw in range(0, 360, 10):
        v = rotate_z(verts, yaw)
        out.append(10.0 * np.log10(
            po_backscatter_sigma(v, faces, k, khat=khat, normals=None,
                                 e0=e0, subdiv=SUBDIV) + 1e-30))
    return np.asarray(out, dtype=float)


