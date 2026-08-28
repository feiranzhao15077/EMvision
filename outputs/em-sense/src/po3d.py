# -*- coding: utf-8 -*-
"""3D 高频物理光学（PO）背向 RCS（纯 NumPy）。

阶段 5 可行性原型：把目标离散成三角面片，在照亮区用
    J = 2 n̂ × H_i（PEC）
远场背向散射积分
    I = Σ_facet J A e^{-i k r̂_s·r_c}
    E_s ∝ r̂_s × (r̂_s × I)，σ = (k²/4π)|r̂_s × (r̂_s × I)|²
面片法向可显式传入（曲面目标取质心处径向，平面目标取面法向）。
解析锚点：平板正入射 PO σ = 4πA²/λ²；PEC 球 PO 收敛到 πa²。
"""

import numpy as np


def _triangle_centroids(subdiv):
    """Centroids of n² equal-area subtriangles, each with weight 1/n²."""
    if not isinstance(subdiv, (int, np.integer)) or subdiv < 1:
        raise ValueError("subdiv must be a positive integer")
    points = []
    for i in range(subdiv):
        for j in range(subdiv - i):
            points.append(((i + 1 / 3) / subdiv, (j + 1 / 3) / subdiv))
            if i + j < subdiv - 1:
                points.append(((i + 2 / 3) / subdiv, (j + 2 / 3) / subdiv))
    return np.asarray(points)


def uv_sphere_mesh(n_theta, n_phi, radius=1.0):
    """UV 球网格，返回 (vertices (N,3), faces (F,3))。

    n_theta 行纬度（含两极），n_phi 列经度。面片法向朝外。
    """
    theta = np.linspace(0.0, np.pi, n_theta)
    phi = np.linspace(0.0, 2.0 * np.pi, n_phi, endpoint=False)
    verts = []
    for t in theta:
        for p in phi:
            verts.append((radius * np.sin(t) * np.cos(p),
                          radius * np.sin(t) * np.sin(p),
                          radius * np.cos(t)))
    verts = np.asarray(verts, dtype=float)
    faces = []

    def idx(i, j):
        return i * n_phi + j

    # 中间纬带：四边形拆两个三角形
    for i in range(n_theta - 1):
        for j in range(n_phi):
            j2 = (j + 1) % n_phi
            faces.append((idx(i, j), idx(i + 1, j), idx(i + 1, j2)))
            faces.append((idx(i, j), idx(i + 1, j2), idx(i, j2)))
    return verts, np.asarray(faces, dtype=int)


def face_normals(verts, faces):
    """由绕向计算单位面法向（假定逆时针朝外）。"""
    v = verts[faces]
    n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
    return n / np.linalg.norm(n, axis=1, keepdims=True)


def radial_normals(verts):
    """球面/旋转体在顶点处的单位径向（曲面 PO 用）。"""
    return verts / np.linalg.norm(verts, axis=1, keepdims=True)


def po_backscatter_sigma(verts, faces, k, khat=None, normals=None, e0=None,
                         subdiv=1):
    """PO 背向 RCS [m²]。入射沿 +x、E0 沿 ẑ（|E_i|=1），背向 r̂_s=-k̂_i。

    只有照亮面片（n̂·k̂_i < 0）贡献电流。
    """
    uv = _triangle_centroids(subdiv)
    if khat is None:
        khat = np.array([1.0, 0.0, 0.0], dtype=float)
    khat = np.asarray(khat, dtype=float)
    khat = khat / np.linalg.norm(khat)
    if e0 is None:
        e0 = np.array([0.0, 0.0, 1.0], dtype=float)  # E_i 极化
    else:
        e0 = np.asarray(e0, dtype=float)
    e0 = e0 - np.dot(e0, khat) * khat                 # 投影到 ⊥ k̂
    e0 = e0 / np.linalg.norm(e0)
    h0 = np.cross(khat, e0)                           # H_i（η=1）
    rs = -khat                                        # 背向

    v = verts[faces]                                  # (F,3,3)
    r_c = v.mean(axis=1)                              # 面心
    if normals is None:
        n_hat = face_normals(verts, faces)
    else:
        n_hat = np.asarray(normals, dtype=float)
        if n_hat.shape[0] == len(verts):
            # 顶点法向 → 面法向（取三顶点平均）
            n_hat = n_hat[faces].mean(axis=1)
        n_hat = n_hat / np.linalg.norm(n_hat, axis=1, keepdims=True)
    area = 0.5 * np.linalg.norm(
        np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), axis=1)
    lit = np.einsum("ij,j->i", n_hat, khat) < 0.0
    idx = np.where(lit)[0]
    if len(idx) == 0:
        return 0.0
    rc = r_c[idx]
    nn = n_hat[idx]
    aa = area[idx]
    if subdiv <= 1:
        phase = np.exp(-1j * k * np.einsum("ij,j->i", rc, rs))
        ei = np.exp(1j * k * np.einsum("ij,j->i", rc, khat))
        hi = h0[None, :] * ei[:, None]
        j_po = 2.0 * np.cross(nn, hi)                 # J = 2 n̂ × H_i
        integral = np.einsum("ij,i,i->j", j_po, aa, phase)
    else:
        # Integrate over the actual triangle; total quadrature weight is A.
        # Chunk phase evaluations to bound memory, avoiding replicated vectors.
        vv = v[idx]
        q = k * (khat - rs)
        phase_integrals = np.empty(len(idx), dtype=complex)
        for start in range(0, len(idx), 512):
            stop = min(start + 512, len(idx))
            tri = vv[start:stop]
            p0 = tri[:, 0] @ q
            p1 = (tri[:, 1] - tri[:, 0]) @ q
            p2 = (tri[:, 2] - tri[:, 0]) @ q
            phase = p0[:, None] + p1[:, None]*uv[:, 0] + p2[:, None]*uv[:, 1]
            phase_integrals[start:stop] = aa[start:stop] * np.exp(1j*phase).mean(axis=1)
        j_po = 2.0 * np.cross(nn, h0)
        integral = np.einsum("ij,i->j", j_po, phase_integrals)
    cross_rs = np.cross(rs, np.cross(rs, integral))   # r̂ × (r̂ × I)
    return (k ** 2 / (4.0 * np.pi)) * np.sum(np.abs(cross_rs) ** 2)


def plasma_roundtrip_factor(f, fp, nu, thickness):
    """透过均匀等离子体层的往返功率因子 |T(f)|⁴（窄带、平板在前近似）。

    与 2D 方向 A 的透过鞘套模型同口径：入射衰减 |T|² × 回波衰减 |T|²。
    """
    from .sheath_microdoppler import slab_transmission
    t = slab_transmission(f, fp, nu, thickness)
    return abs(t) ** 4
