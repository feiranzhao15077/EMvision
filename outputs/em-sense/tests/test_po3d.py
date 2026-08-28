# -*- coding: utf-8 -*-
"""3D PO 面片法测试（阶段 5 可行性原型）。"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.mie3d import backscatter_sigma
from src.po3d import (
    _triangle_centroids,
    plasma_roundtrip_factor, po_backscatter_sigma, radial_normals,
    uv_sphere_mesh,
)


def test_po_sphere_matches_mie():
    """ka=10/20/40 时 PO（160×240 网格）与 Mie 相差 <5%。"""
    verts, faces = uv_sphere_mesh(160, 240)
    norms = radial_normals(verts)
    for ka in (10.0, 20.0, 40.0):
        po = po_backscatter_sigma(verts, faces, ka, normals=norms)
        mie = backscatter_sigma(ka)
        assert abs(po - mie) / mie < 0.05, (ka, po, mie)


def test_po_mesh_convergence():
    """ka=20 时网格加密后 σ_PO 与 Mie 的偏差应小于粗网格。"""
    ka = 20.0
    mie = backscatter_sigma(ka)
    vc, fc = uv_sphere_mesh(16, 24)
    vf, ff = uv_sphere_mesh(120, 180)
    coarse = po_backscatter_sigma(vc, fc, ka,
                                  normals=radial_normals(vc))
    fine = po_backscatter_sigma(vf, ff, ka,
                                normals=radial_normals(vf))
    assert abs(fine - mie) < abs(coarse - mie), (coarse, fine, mie)


def test_po_flat_plate():
    """平板正入射 PO：σ = 4πA²/λ²（经典解析锚点）。"""
    L = 1.0
    verts = np.array([[0, 0, 0], [L, 0, 0], [L, L, 0], [0, L, 0]],
                     dtype=float)
    faces = np.array([[0, 1, 2], [0, 2, 3]], dtype=int)
    norms = np.array([[0, 0, -1], [0, 0, -1]], dtype=float)
    f = 10e9
    lam = 299792458.0 / f
    k = 2.0 * np.pi / lam
    # 平板法向 -ẑ 朝向光源（k̂_i=+ẑ），E 用 x̂ 极化
    expected = 4.0 * np.pi * L ** 4 / lam ** 2
    for subdiv in (1, 2, 8, 32):
        sigma = po_backscatter_sigma(verts, faces, k,
                    khat=np.array([0., 0., 1.]), normals=norms,
                    e0=np.array([1., 0., 0.]), subdiv=subdiv)
        assert abs(sigma - expected) / expected < 1e-10, (subdiv, sigma, expected)


def test_triangle_quadrature_domain_and_moments():
    for n in (1, 2, 8, 32):
        uv = _triangle_centroids(n)
        assert uv.shape == (n*n, 2)
        assert np.all(uv >= 0) and np.all(uv.sum(axis=1) <= 1)
        assert np.allclose(uv.mean(axis=0), 1/3, atol=1e-14)


def test_oblique_plate_quadrature_converges():
    # Independent rectangular-aperture Fourier integral, E along y.
    L, k, angle = 1.0, 7.0, 0.31
    v = np.array([[0,0,0], [L,0,0], [L,L,0], [0,L,0]], dtype=float)
    f = np.array([[0,1,2], [0,2,3]])
    normals = np.array([[0.,0.,-1.], [0.,0.,-1.]])
    khat = np.array([np.sin(angle), 0., np.cos(angle)])
    expected = k**2/np.pi * L**4 * np.cos(angle)**2 * np.sinc(k*L*np.sin(angle)/np.pi)**2
    vals = [po_backscatter_sigma(v, f, k, khat=khat, normals=normals,
                    e0=np.array([0.,1.,0.]), subdiv=n) for n in (4,8,16,32)]
    errors = np.abs(np.array(vals) - expected)
    assert np.all(np.diff(errors) < 0), errors
    assert errors[-1]/expected < 0.002, (vals, expected)
    reversed_val = po_backscatter_sigma(v, f[:, ::-1], k, khat=khat,
                    normals=normals, e0=np.array([0.,1.,0.]), subdiv=32)
    assert np.isclose(reversed_val, vals[-1], rtol=1e-12)


def test_plasma_roundtrip_factor():
    """|T|⁴ 因子：fp=0 为 1，fp 增大单调衰减（fp<f 与 fp>f 区间）。"""
    f = 10e9
    assert abs(plasma_roundtrip_factor(f, 0.0, 2.4e9, 0.02) - 1.0) < 1e-12
    f1 = plasma_roundtrip_factor(f, 8e9, 2.4e9, 0.02)
    f2 = plasma_roundtrip_factor(f, 12e9, 2.4e9, 0.02)
    assert 0.0 < f2 < f1 < 1.0, (f1, f2)


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_") and callable(test):
            test()
    print("po3d tests passed")
