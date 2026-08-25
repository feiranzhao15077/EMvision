# -*- coding: utf-8 -*-
"""四旋翼无人机精修展示模型（仅可视化，不参与 PO/识别仿真）。

与仿真链路完全解耦：不写 data/*.json、不新增 figures/ 成果图、
不改 src/target3d.py 的 PO 网格。整体包络与仿真模型一致
（电机对角线约 0.44 m、旋翼半径 0.06 m、机身约 0.15 m），
部件造型做精细化：三层递缩机身、八棱机臂（根部加强套）、
电机圆筒（底座加强）、电机轴 + 四片外延桨叶 + 旋翼毂、云台相机、
起落架（4 腿 + 2 滑橇）、顶部 GPS 罩与偏置天线。

产出：docs/assets/refined_drone_preview.png
"""

import os

import numpy as np
import matplotlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("MPLCONFIGDIR", os.path.join(ROOT, ".mplcache"))

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False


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
    """中心 center、尺寸 size 的盒，绕 z 轴转 yaw。返回 (v, f, n)。"""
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
    """沿 axis 的圆柱（半径 radius、长 length），返回 (v, f, n)。"""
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
        tris.append((i, j, n_seg + j))
        tris.append((i, n_seg + j, n_seg + i))
        ns.append(nrm[i])
        ns.append(nrm[i])
        if caps:
            tris.append((2 * n_seg, j, i))
            tris.append((2 * n_seg + 1, n_seg + i, n_seg + j))
            ns.append(nrm[2 * n_seg])
            ns.append(nrm[2 * n_seg + 1])
    verts = verts @ rmat.T + np.asarray(center, dtype=float)
    ns = np.asarray(ns, dtype=float) @ rmat.T
    return verts, np.asarray(tris, dtype=int), ns


def refined_quadrotor_mesh(yaw_deg=0.0, pitch_deg=0.0, roll_deg=0.0):
    """精修四旋翼展示网格。返回 (verts, faces, normals, parts)。

    parts: [(name, 面片索引数组)]，用于着色与溯源。仅展示用途，
    不进 PO/识别链路。
    """
    parts_verts, parts_faces, parts_normals, names = [], [], [], []

    def add(v, f, n, name):
        parts_verts.append(v)
        parts_faces.append(f)
        parts_normals.append(n)
        names.append(name)

    # 机身：三层递缩盒体模拟圆润过渡（下舱包住机臂根部）
    add(*_box((0.0, 0.0, 0.016), (0.075, 0.075, 0.022)), "body_low")
    add(*_box((0.0, 0.0, 0.028), (0.062, 0.062, 0.020)), "body_mid")
    add(*_box((0.0, 0.0, 0.040), (0.048, 0.048, 0.012)), "body_top")

    # 顶部 GPS 传感器罩（居中）+ 天线（偏置）
    add(*_cylinder((0.0, 0.0, 0.053), (0.0, 0.0, 1.0), 0.014, 0.010, 14),
        "gps")
    add(*_cylinder((0.024, 0.024, 0.058), (0.0, 0.0, 1.0), 0.0025, 0.026,
                   8), "antenna")

    # 云台 + 相机（机身下方居中）
    add(*_cylinder((0.0, 0.0, -0.004), (0.0, 0.0, 1.0), 0.010, 0.012, 10),
        "gimbal")
    add(*_box((0.0, 0.0, -0.014), (0.016, 0.016, 0.010)), "camera")

    # 4 条八棱机臂（沿对角线，长轴 0.180 m，外端伸入电机底座）+ 根部加强套
    arm_r, arm_len = 0.011, 0.180
    for k in range(4):
        th = np.deg2rad(45.0 + 90.0 * k)
        axis = np.array([np.cos(th), np.sin(th), 0.0])
        cx, cy = 0.098 * np.cos(th), 0.098 * np.sin(th)
        add(*_cylinder((cx, cy, 0.020), axis, arm_r, arm_len, 8),
            "arm%d" % k)
        bx, by = 0.040 * np.cos(th), 0.040 * np.sin(th)
        add(*_cylinder((bx, by, 0.020), axis, 0.014, 0.034, 8),
            "cuff%d" % k)

    # 电机圆筒（底座加强）+ 电机轴 + 双叶桨 + 旋翼毂
    motor_r, rotor_r = 0.018, 0.060
    for k in range(4):
        th = np.deg2rad(45.0 + 90.0 * k)
        cx, cy = 0.210 * np.cos(th), 0.210 * np.sin(th)
        add(*_cylinder((cx, cy, 0.020), (0.0, 0.0, 1.0), 0.024, 0.006,
                       16), "motorbase%d" % k)
        add(*_cylinder((cx, cy, 0.032), (0.0, 0.0, 1.0),
                       motor_r, 0.018, 16), "motor%d" % k)
        add(*_cylinder((cx, cy, 0.044), (0.0, 0.0, 1.0), 0.014, 0.006,
                       16), "cap%d" % k)
        add(*_cylinder((cx, cy, 0.0505), (0.0, 0.0, 1.0), 0.0045, 0.007,
                       10), "shaft%d" % k)
        for b in range(4):
            ba = th + 0.5 * np.pi * b
            s = 1.0 if b % 2 == 0 else -1.0
            dx, dy = s * 0.030 * np.cos(ba), s * 0.030 * np.sin(ba)
            add(*_box((cx + dx, cy + dy, 0.052), (0.060, 0.008, 0.0015),
                      yaw=ba), "blade%d_%d" % (k, b))
        add(*_cylinder((cx, cy, 0.0585), (0.0, 0.0, 1.0), 0.008, 0.009,
                       12), "hub%d" % k)

    # 起落架：4 腿（机身底部安装座过渡）+ 2 滑橇
    for k in range(4):
        sx = 0.045 if k % 2 == 0 else -0.045
        sy = 0.045 if k // 2 == 0 else -0.045
        add(*_box((sx, sy, 0.002), (0.014, 0.014, 0.010)), "mount%d" % k)
        add(*_cylinder((sx, sy, -0.014), (0.0, 0.0, 1.0), 0.006, 0.040,
                       8), "leg%d" % k)
    for k, sy in ((0, -0.058), (1, 0.058)):
        add(*_box((0.0, sy, -0.037), (0.120, 0.010, 0.006)), "skid%d" % k)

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


_COLORS = {
    "body": "#9aa5b1", "gps": "#8f9aa6", "arm": "#1f77b4",
    "cuff": "#1f77b4", "motor": "#2f3a4a", "cap": "#2f3a4a",
    "shaft": "#555555", "blade": "#d62728", "hub": "#2f3a4a",
    "leg": "#7f7f7f", "mount": "#7f7f7f", "skid": "#7f7f7f",
    "antenna": "#444444", "gimbal": "#333333", "camera": "#222222",
}


def _part_color(name):
    for key in _COLORS:
        if name.startswith(key):
            return _COLORS[key]
    return "#888888"


def _rgb(color):
    """#rrggbb -> (r, g, b)，值域 0..1。"""
    c = color.lstrip("#")
    return tuple(int(c[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def render_preview(out_path, dpi=200):
    """渲染精修四旋翼展示图（等轴测 + 俯视双视图）。"""
    verts, faces, normals, parts = refined_quadrotor_mesh()
    light = np.array([-0.35, 0.45, 0.82])
    light = light / np.linalg.norm(light)
    fig = plt.figure(figsize=(12.4, 6.2))
    views = ((28, -55, "(a) 等轴测"), (90, -90, "(b) 俯视"))
    for idx, (elev, azim, label) in enumerate(views, 1):
        ax = fig.add_subplot(1, 2, idx, projection="3d")
        for name, fidx in parts:
            tris = verts[faces[fidx]]
            fns = normals[faces[fidx]].mean(axis=1)
            lam = 0.55 + 0.45 * np.clip(fns @ light, 0.0, 1.0)
            base = _rgb(_part_color(name))
            fc = [tuple(v * l for v in base) for l in lam]
            pc = Poly3DCollection(
                tris, facecolor=fc, edgecolor="k", linewidths=0.10,
                alpha=0.5 if name.startswith("blade") else 0.95)
            ax.add_collection3d(pc)
        if idx == 1:
            for r, a in ((0.26, 0.10), (0.14, 0.14)):
                ang = np.linspace(0.0, 2.0 * np.pi, 48, endpoint=False)
                ring = np.column_stack([r * np.cos(ang), r * np.sin(ang),
                                        np.full(48, -0.046)])
                ax.add_collection3d(Poly3DCollection(
                    [ring], facecolor="black", alpha=a, edgecolor="none"))
        lim = 0.30
        ax.set_xlim(-lim, lim)
        ax.set_ylim(-lim, lim)
        ax.set_zlim(-lim, lim)
        ax.set_xlabel("x (m)")
        ax.set_ylabel("y (m)")
        ax.set_zlabel("z (m)")
        ax.set_title(label, fontsize=12)
        ax.view_init(elev=elev, azim=azim)
        if idx == 2:
            ax.set_axis_off()
            for pane in (ax.xaxis.pane, ax.yaxis.pane, ax.zaxis.pane):
                pane.set_visible(False)
    fig.suptitle(
        "四旋翼无人机精修展示模型（%d 顶点 / %d 面片；仅可视化，"
        "不参与 PO/识别，不改动仿真数字）"
        % (len(verts), len(faces)), y=0.99, fontsize=13)
    fig.tight_layout()
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    fig.savefig(out_path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    return verts, faces, normals, parts


def main():
    out = os.path.join(ROOT, "docs", "assets", "refined_drone_preview.png")
    verts, faces, normals, parts = render_preview(out)
    print("精修网格：%d 顶点 / %d 面片" % (len(verts), len(faces)))
    for name, fidx in parts:
        print("  %-10s %4d 面片" % (name, len(fidx)))
    print("已保存 %s" % out)


if __name__ == "__main__":
    main()
