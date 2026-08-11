# -*- coding: utf-8 -*-
"""目标几何建模：顶视图四旋翼无人机（X 形）等。

用于在 2D TMz FDTD 中构建任意形状的 PEC/介质目标。
模型以自身中心为原点，x 向右、y 向上；支持绕 z 轴旋转（偏航角）。
"""

import numpy as np


def _rotated_rect(px, py, cx, cy, half_len, half_wid, angle_deg):
    """旋转矩形内判断（长轴沿 angle_deg 方向）。"""
    a = np.deg2rad(angle_deg)
    dx, dy = px - cx, py - cy
    xr = dx * np.cos(a) + dy * np.sin(a)
    yr = -dx * np.sin(a) + dy * np.cos(a)
    return (np.abs(xr) <= half_len) & (np.abs(yr) <= half_wid)


class DroneModel:
    """顶视图四旋翼无人机（X 形构型）。

    参数（米）
    ----
    body_half : 机身半边长（正方形机身）
    body_round_r : 机身圆角半径
    arm_len : 机身边缘到旋翼中心的机臂长度
    arm_half_wid : 机臂半宽
    rotor_r : 旋翼半径（旋翼盘近似）
    """

    def __init__(self, body_half=0.045, body_round_r=0.025,
                 arm_len=0.10, arm_half_wid=0.008, rotor_r=0.060):
        self.body_half = body_half
        self.body_round_r = min(body_round_r, body_half)
        self.arm_len = arm_len
        self.arm_half_wid = arm_half_wid
        self.rotor_r = rotor_r
        # 模型最大半径（用于布置 NFFF 轮廓与网格）
        self.max_radius = np.sqrt(2.0) * (body_half + arm_len) + rotor_r

    def sample(self, xx, yy, yaw_deg=0.0):
        """返回与 xx/yy 同形状的布尔数组：点是否在无人机内。

        xx, yy 为相对模型中心的物理坐标（米）。yaw_deg 为绕 z 轴偏航角。
        """
        if yaw_deg:
            a = np.deg2rad(yaw_deg)
            xr = xx * np.cos(a) + yy * np.sin(a)
            yr = -xx * np.sin(a) + yy * np.cos(a)
            xx, yy = xr, yr

        inside = np.zeros(np.broadcast(xx, yy).shape, dtype=bool)
        b = self.body_half
        # 机身：方形 + 四角圆角
        inside |= (np.abs(xx) <= b) & (np.abs(yy) <= b)
        r = self.body_round_r
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                cx, cy = sx * (b - r), sy * (b - r)
                inside |= (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r
        # 四条机臂（沿对角线）+ 旋翼
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                angle = np.degrees(np.arctan2(sy, sx))
                # 机臂：机身角到旋翼中心的细长矩形
                acx = sx * (b + self.arm_len / 2.0)
                acy = sy * (b + self.arm_len / 2.0)
                half_len = self.arm_len / np.sqrt(2.0)
                inside |= _rotated_rect(xx, yy, acx, acy, half_len,
                                        self.arm_half_wid, angle)
                # 旋翼盘
                rcx = sx * (b + self.arm_len)
                rcy = sy * (b + self.arm_len)
                inside |= (xx - rcx) ** 2 + (yy - rcy) ** 2 <= self.rotor_r ** 2
        return inside

    def sample_parts(self, xx, yy, yaw_deg=0.0):
        """返回整数数组：0=空，1=机身，2=机臂，3=旋翼（用于渲染）。"""
        if yaw_deg:
            a = np.deg2rad(yaw_deg)
            xr = xx * np.cos(a) + yy * np.sin(a)
            yr = -xx * np.sin(a) + yy * np.cos(a)
            xx, yy = xr, yr
        shape = np.broadcast(xx, yy).shape
        out = np.zeros(shape, dtype=np.int8)
        b = self.body_half
        r = self.body_round_r
        body = (np.abs(xx) <= b) & (np.abs(yy) <= b)
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                cx, cy = sx * (b - r), sy * (b - r)
                body |= (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r
        out[body] = 1
        arm = np.zeros(shape, dtype=bool)
        rot = np.zeros(shape, dtype=bool)
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                angle = np.degrees(np.arctan2(sy, sx))
                acx = sx * (b + self.arm_len / 2.0)
                acy = sy * (b + self.arm_len / 2.0)
                arm |= _rotated_rect(xx, yy, acx, acy,
                                     self.arm_len / np.sqrt(2.0),
                                     self.arm_half_wid, angle)
                rcx = sx * (b + self.arm_len)
                rcy = sy * (b + self.arm_len)
                rot |= (xx - rcx) ** 2 + (yy - rcy) ** 2 <= self.rotor_r ** 2
        out[arm] = 2
        out[rot] = 3
        return out


def rasterize_mask(sample_fn, nx, ny, ds, ic, jc, sub=6):
    """把采样函数栅格化为 (nx,ny) 的面积占比掩模（0-1，亚网格平滑）。

    sample_fn(xx, yy) 接收相对模型中心的物理坐标（米）。
    (ic, jc) 为模型中心所在单元（同 FDTD 网格约定）。
    返回 (nx, ny) 的 float 数组：每个单元内落在目标内的子采样占比。
    """
    coords = (np.arange(nx * sub) + 0.5) / sub - 0.5 - ic
    xx = coords[:, None] * ds          # (nx*sub, 1)
    yy = coords[None, :] * ds          # (1, ny*sub)
    fine = sample_fn(xx, yy).astype(float)
    return fine.reshape(nx, sub, ny, sub).mean(axis=(1, 3))
