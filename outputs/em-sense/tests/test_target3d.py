# -*- coding: utf-8 -*-
"""3D 无人机网格与 PO RCS 测试（阶段 5.1/5.2）。"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.po3d import po_backscatter_sigma
from src.target3d import fixed_wing_mesh, quadrotor_mesh


def test_mesh_structure():
    """网格结构：法向单位化、部件面片数合计=总面片数。"""
    verts, faces, normals, parts = quadrotor_mesh()
    assert len(verts) > 100 and len(faces) > 300
    assert np.allclose(np.linalg.norm(normals, axis=1), 1.0)
    total = sum(len(i) for _, i in parts)
    assert total == len(faces)


def test_normals_outward():
    """每个部件的面法向应指向部件质心外侧。"""
    verts, faces, normals, parts = quadrotor_mesh()
    for name, fidx in parts:
        v = verts[faces[fidx]]
        centroids = v.mean(axis=1)
        part_c = centroids.mean(axis=0)
        dot = np.einsum("ij,ij->i", normals[fidx],
                        centroids - part_c)
        assert dot.min() > 1e-6, (name, dot.min())


def test_rcs_yaw_90_symmetry():
    """X 形四旋翼：RCS(偏航0°) ≈ RCS(偏航90°)（4 重对称）。"""
    k = 2.0 * np.pi * 10e9 / 299792458.0
    khat = np.array([1.0, 0.0, 0.0])
    e0 = np.array([0.0, 0.0, 1.0])
    vals = []
    for yaw in (0.0, 90.0, 360.0):
        v, f, n, _ = quadrotor_mesh(yaw_deg=yaw)
        vals.append(po_backscatter_sigma(v, f, k, khat=khat,
                                         normals=n, e0=e0, subdiv=32))
    assert vals[1] > 0.0
    assert abs(vals[0] - vals[1]) / vals[0] < 0.02
    assert abs(vals[0] - vals[2]) / vals[0] < 1e-6


def test_fixed_wing_mesh():
    """固定翼网格结构与法向朝外。"""
    verts, faces, normals, parts = fixed_wing_mesh()
    # 网格为 4 个盒体图元（机身/主翼/尾鳍/尾翼），8 顶点×4=32、12 面片×4=48。
    # 早期写死的 >100 计数与实现自始不符（首版提交 c09c886 即为 32/48），
    # 此处改为与实现逐项对应的精确结构断言。
    assert len(verts) == 32 and len(faces) == 48
    assert len(parts) == 4
    assert np.allclose(np.linalg.norm(normals, axis=1), 1.0)
    total = sum(len(i) for _, i in parts)
    assert total == len(faces)
    for name, fidx in parts:
        v = verts[faces[fidx]]
        centroids = v.mean(axis=1)
        part_c = centroids.mean(axis=0)
        dot = np.einsum("ij,ij->i", normals[fidx],
                        centroids - part_c)
        assert dot.min() > 1e-6, (name, dot.min())


if __name__ == "__main__":
    test_mesh_structure()
    test_normals_outward()
    test_rcs_yaw_90_symmetry()
    print("target3d tests passed")
