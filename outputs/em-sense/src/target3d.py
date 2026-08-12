# -*- coding: utf-8 -*-
"""3D 四旋翼无人机三角网格（阶段 5.1，纯 NumPy）。

由解析图元组装：圆角机身盒 + 4 条 45° 机臂 + 4 个电机盒 +
4 个旋翼盘（薄圆柱）。每个面片带显式外向单位法向，支持
偏航/俯仰/横滚旋转，可直接喂给 PO 求解器（src/po3d.py）。

简化说明（如实披露）：旋翼用实心盘近似（真实为细长桨叶，盘面正入射
会高估镜面回波）；PO 为一阶近似，不含多次散射与边缘绕射。
"""

import numpy as np


def _rot_axis(axis):
    """把局部 z 轴转到 axis 的旋转矩阵。"""
    a = np.asarray(axis, dtype=float)
    a = a / np.linalg.norm(a)
    ref = np.array([0.0, 0.0, 1.0])
    if abs(np.dot(a, ref)) > 0.999:
        u = np.array([1.0, 0.0, 0.0])
    else:
        u = np.cross(ref, a)
        u = u / np.linalg.norm(u)
    v = np.cross(a, u)
    return np.column_stack([u, v, a])


def _box(center, size, yaw=0.0):
    """中心 center、尺寸 size 的盒，绕 z 轴转 yaw。返回 (v,f,n)。"""
    sx, sy, sz = size
    c = np.array(center, dtype=float)
    corners = np.array([[x, y, z]
                        for x in (-sx, sx) for y in (-sy, sy)
                        for z in (-sz, sz)], dtype=float)
    faces = [
        (0, 1, 3, 2), (4, 6, 7, 5),     # -x, +x
        (0, 4, 5, 1), (2, 3, 7, 6),     # -y, +y
        (0, 2, 6, 4), (1, 5, 7, 3),     # -z, +z
    ]
    normals = [
        (-1, 0, 0), (1, 0, 0),
        (0, -1, 0), (0, 1, 0),
        (0, 0, -1), (0, 0, 1),
    ]
    if yaw:
        rz = np.array([[np.cos(yaw), -np.sin(yaw), 0],
                       [np.sin(yaw), np.cos(yaw), 0],
                       [0, 0, 1]])
        corners = corners @ rz.T
        normals = np.asarray(normals, dtype=float) @ rz.T
    verts = corners + c
    tris, ns = [], []
    for q, n in zip(faces, normals):
        i0, i1, i2, i3 = q
        tris.append((i0, i1, i2))
        tris.append((i0, i2, i3))
        ns.append(n)
        ns.append(n)
    return verts, np.asarray(tris, dtype=int), np.asarray(ns, dtype=float)


def _cylinder(center, axis, radius, length, n_seg, caps=True):
    """沿 axis 的圆柱（半径 radius、长 length），返回 (v,f,n)。"""
    rmat = _rot_axis(axis)
    ang = np.linspace(0.0, 2.0 * np.pi, n_seg, endpoint=False)
    ring = np.column_stack([radius * np.cos(ang),
                            radius * np.sin(ang),
                            np.zeros(n_seg)])
    z0, z1 = -length / 2.0, length / 2.0
    lo = ring + np.array([0.0, 0.0, z0])
    hi = ring + np.array([0.0, 0.0, z1])
    verts = np.vstack([lo, hi,
                       np.array([0.0, 0.0, z0]), np.array([0.0, 0.0, z1])])
    nrm = np.vstack([np.column_stack([np.cos(ang), np.sin(ang),
                                      np.zeros(n_seg)]),
                     np.column_stack([np.cos(ang), np.sin(ang),
                                      np.zeros(n_seg)]),
                     [0.0, 0.0, -1.0], [0.0, 0.0, 1.0]])
    tris, ns = [], []
    for i in range(n_seg):
        j = (i + 1) % n_seg
        tris.append((i, j, n_seg + j))       # 侧壁
        tris.append((i, n_seg + j, n_seg + i))
        ns.append(nrm[i]); ns.append(nrm[i])
        if caps:
            tris.append((2 * n_seg, j, i))   # 下底（朝 -z）
            tris.append((2 * n_seg + 1, n_seg + i, n_seg + j))  # 上底
            ns.append(nrm[2 * n_seg])
            ns.append(nrm[2 * n_seg + 1])
    verts = verts @ rmat.T + np.asarray(center, dtype=float)
    ns = np.asarray(ns, dtype=float) @ rmat.T
    return verts, np.asarray(tris, dtype=int), ns


def quadrotor_mesh(yaw_deg=0.0, pitch_deg=0.0, roll_deg=0.0):
    """四旋翼无人机三角网格。返回 (verts, faces, normals, parts)。

    parts: [(name, 面片索引数组)]，用于着色与溯源。
    """
    parts_verts, parts_faces, parts_normals, names = [], [], [], []

    # 机身（圆角效果由盒近似）
    v, f, n = _box((0.0, 0.0, 0.015), (0.08, 0.08, 0.035))
    parts_verts.append(v); parts_faces.append(f); parts_normals.append(n)
    names.append("body")

    # 4 条机臂（沿对角线，长轴 0.16 m）
    arm_len, arm_w = 0.16, 0.022
    for k in range(4):
        th = np.deg2rad(45.0 + 90.0 * k)
        cx, cy = 0.11 * np.cos(th), 0.11 * np.sin(th)
        v, f, n = _box((cx, cy, 0.012), (arm_len, arm_w, arm_w),
                       yaw=th)
        parts_verts.append(v); parts_faces.append(f); parts_normals.append(n)
        names.append("arm%d" % k)

    # 4 个电机盒 + 旋翼盘
    rotor_r, motor_r = 0.06, 0.018
    for k in range(4):
        th = np.deg2rad(45.0 + 90.0 * k)
        cx, cy = 0.22 * np.cos(th), 0.22 * np.sin(th)
        v, f, n = _box((cx, cy, 0.030), (2 * motor_r, 2 * motor_r,
                                         0.02))
        parts_verts.append(v); parts_faces.append(f); parts_normals.append(n)
        names.append("motor%d" % k)
        v, f, n = _cylinder((cx, cy, 0.050), (0.0, 0.0, 1.0),
                            rotor_r, 0.004, 24)
        parts_verts.append(v); parts_faces.append(f); parts_normals.append(n)
        names.append("rotor%d" % k)

    verts = np.vstack(parts_verts)
    faces, normals, parts = [], [], []
    vert_offset = 0
    face_offset = 0
    for i, (f, n) in enumerate(zip(parts_faces, parts_normals)):
        faces.append(f + vert_offset)
        normals.append(n)
        parts.append((names[i], np.arange(len(f)) + face_offset))
        vert_offset += len(parts_verts[i])
        face_offset += len(f)
    faces = np.vstack(faces)
    normals = np.vstack(normals)

    # 姿态旋转
    yaw = np.deg2rad(yaw_deg)
    pitch = np.deg2rad(pitch_deg)
    roll = np.deg2rad(roll_deg)
    rz = np.array([[np.cos(yaw), -np.sin(yaw), 0],
                   [np.sin(yaw), np.cos(yaw), 0], [0, 0, 1]])
    ry = np.array([[np.cos(pitch), 0, np.sin(pitch)],
                   [0, 1, 0], [-np.sin(pitch), 0, np.cos(pitch)]])
    rx = np.array([[1, 0, 0],
                   [0, np.cos(roll), -np.sin(roll)],
                   [0, np.sin(roll), np.cos(roll)]])
    rmat = rz @ ry @ rx
    verts = verts @ rmat.T
    normals = normals @ rmat.T
    return verts, faces, normals, parts


def fixed_wing_mesh(yaw_deg=0.0, pitch_deg=0.0, roll_deg=0.0):
    """简化固定翼无人机网格（机身 + 主翼 + 尾鳍 + 尾翼）。"""
    parts_verts, parts_faces, parts_normals, names = [], [], [], []

    v, f, n = _box((0.0, 0.0, 0.03), (0.50, 0.06, 0.08))
    parts_verts.append(v); parts_faces.append(f); parts_normals.append(n)
    names.append("body")

    v, f, n = _box((0.0, 0.0, 0.0), (0.12, 1.00, 0.015))
    parts_verts.append(v); parts_faces.append(f); parts_normals.append(n)
    names.append("wing")

    v, f, n = _box((-0.22, 0.0, 0.09), (0.02, 0.12, 0.15))
    parts_verts.append(v); parts_faces.append(f); parts_normals.append(n)
    names.append("tailfin")

    v, f, n = _box((-0.22, 0.0, 0.03), (0.15, 0.30, 0.01))
    parts_verts.append(v); parts_faces.append(f); parts_normals.append(n)
    names.append("tailstab")

    verts = np.vstack(parts_verts)
    faces, normals, parts = [], [], []
    vert_offset = 0
    face_offset = 0
    for i, (f, n) in enumerate(zip(parts_faces, parts_normals)):
        faces.append(f + vert_offset)
        normals.append(n)
        parts.append((names[i], np.arange(len(f)) + face_offset))
        vert_offset += len(parts_verts[i])
        face_offset += len(f)
    faces = np.vstack(faces)
    normals = np.vstack(normals)

    yaw = np.deg2rad(yaw_deg)
    pitch = np.deg2rad(pitch_deg)
    roll = np.deg2rad(roll_deg)
    rz = np.array([[np.cos(yaw), -np.sin(yaw), 0],
                   [np.sin(yaw), np.cos(yaw), 0], [0, 0, 1]])
    ry = np.array([[np.cos(pitch), 0, np.sin(pitch)],
                   [0, 1, 0], [-np.sin(pitch), 0, np.cos(pitch)]])
    rx = np.array([[1, 0, 0],
                   [0, np.cos(roll), -np.sin(roll)],
                   [0, np.sin(roll), np.cos(roll)]])
    rmat = rz @ ry @ rx
    verts = verts @ rmat.T
    normals = normals @ rmat.T
    return verts, faces, normals, parts
