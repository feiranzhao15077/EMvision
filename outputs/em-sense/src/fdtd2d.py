# -*- coding: utf-8 -*-
"""2D TMz 时域有限差分（FDTD）电磁散射仿真器。

功能：
- Yee 网格 + CPML 吸收边界；
- TF/SF 总场-散射场平面波注入；
- 近场-远场变换（NFFF）计算二维双站 RCS；
- PEC 圆柱体散射，并用 Mie 级数解析解验证。

参考：Taflove & Hagness, Computational Electrodynamics (3rd ed.)。
"""

import numpy as np

from .constants import C0, MU0, EPS0, ETA0
from .target_geometry import rasterize_mask


def cpml_profile(n, pml, ds, dt, order=3, r0=1e-4, kappa_max=10.0):
    """一维 CPML 系数（沿某坐标轴），返回 (kappa, b, c)。

    非 PML 区域 kappa=1、b=1、c=0，psi 累加项恒为 0。
    """
    kappa = np.ones(n)
    b = np.ones(n)
    c = np.zeros(n)
    if pml <= 0:
        return kappa, b, c
    sigma_max = -(order + 1.0) * EPS0 * C0 / (2.0 * pml * ds) * np.log(r0)
    alpha_max = 0.05 * 2.0 * np.pi * EPS0
    for i in range(n):
        if i < pml:
            d = (pml - i) / pml          # 左端：界面处 d->0，外边界 d=1
        elif i >= n - pml:
            d = (i - (n - pml) + 1) / pml  # 右端：界面处 d->0，外边界 d=1
        else:
            continue  # 内部区域保持 kappa=1, b=1, c=0
        if d <= 0.0:
            continue
        sigma = sigma_max * d ** order
        alpha = alpha_max * d ** order
        k = 1.0 + (kappa_max - 1.0) * d ** order
        kappa[i] = k
        bb = np.exp(-(sigma / k + alpha) * dt / EPS0)
        b[i] = bb
        c[i] = sigma / (sigma * k + k * k * alpha) * (bb - 1.0)
    return kappa, b, c


class TMzFDTD2D:
    """二维 TMz Yee 网格（Ez/Hx/Hy），含 CPML 更新方程。"""

    def __init__(self, nx, ny, ds, dt, pml=12, order=3, r0=1e-4, kappa_max=10.0,
                 eps_r=None, omega_p=None, nu=None):
        self.nx = int(nx)
        self.ny = int(ny)
        self.ds = ds
        self.dt = dt
        self.pml = pml
        self.Ez = np.zeros((self.nx, self.ny))
        self.Hx = np.zeros((self.nx, self.ny))  # Hx[i,j] 位于 (i, j+1/2)
        self.Hy = np.zeros((self.nx, self.ny))  # Hy[i,j] 位于 (i+1/2, j)
        self.kap_x, self.b_x, self.c_x = cpml_profile(
            self.nx, pml, ds, dt, order, r0, kappa_max
        )
        self.kap_y, self.b_y, self.c_y = cpml_profile(
            self.ny, pml, ds, dt, order, r0, kappa_max
        )
        self.psi_hxy = np.zeros((self.nx, self.ny))
        self.psi_hyx = np.zeros((self.nx, self.ny))
        self.psi_ezx = np.zeros((self.nx, self.ny))
        self.psi_ezy = np.zeros((self.nx, self.ny))
        # 空间变化的相对介电常数（默认真空）
        self.eps_r = (np.ones((self.nx, self.ny)) if eps_r is None
                      else np.asarray(eps_r, dtype=float))
        # Drude 等离子体参数（ADE 极化电流）
        if omega_p is None:
            self.omega_p = np.zeros((self.nx, self.ny))
        else:
            self.omega_p = np.asarray(omega_p, dtype=float)
        if nu is None:
            self.nu = np.zeros((self.nx, self.ny))
        else:
            self.nu = np.asarray(nu, dtype=float)
        self.Jz = np.zeros((self.nx, self.ny))
        denom = 1.0 + self.nu * dt / 2.0
        self.kp = (1.0 - self.nu * dt / 2.0) / denom
        self.bp = EPS0 * self.omega_p ** 2 * dt / denom
        self.t = 0.0

    def _update_hx(self):
        # ∂Hx/∂t = -(1/μ) ∂Ez/∂y
        dEz = self.Ez[:, 1:] - self.Ez[:, :-1]
        self.Hx[:, :-1] -= (self.dt / MU0) * (
            dEz / (self.ds * self.kap_y[None, :-1]) + self.psi_hxy[:, :-1]
        )
        self.psi_hxy[:, :-1] = (
            self.b_y[None, :-1] * self.psi_hxy[:, :-1]
            + self.c_y[None, :-1] * dEz / self.ds
        )

    def _update_hy(self):
        # ∂Hy/∂t = +(1/μ) ∂Ez/∂x
        dEz = self.Ez[1:, :] - self.Ez[:-1, :]
        self.Hy[:-1, :] += (self.dt / MU0) * (
            dEz / (self.ds * self.kap_x[:-1, None]) + self.psi_hyx[:-1, :]
        )
        self.psi_hyx[:-1, :] = (
            self.b_x[:-1, None] * self.psi_hyx[:-1, :]
            + self.c_x[:-1, None] * dEz / self.ds
        )

    def _update_ez(self):
        dHy = self.Hy[1:-1, :] - self.Hy[:-2, :]
        dHx = self.Hx[:, 1:] - self.Hx[:, :-1]
        self.Ez[1:-1, 1:-1] += (self.dt / (EPS0 * self.eps_r[1:-1, 1:-1])) * (
            dHy[:, 1:-1] / (self.ds * self.kap_x[1:-1, None])
            + self.psi_ezx[1:-1, 1:-1]
            - dHx[1:-1, :-1] / (self.ds * self.kap_y[1:-1, None])
            - self.psi_ezy[1:-1, 1:-1]
        )
        # Drude 电流项（等离子体区）：∂E/∂t = (1/ε0)(∇×H - J)
        self.Ez[1:-1, 1:-1] -= (self.dt / EPS0) * self.Jz[1:-1, 1:-1]
        self.psi_ezx[1:-1, 1:-1] = (
            self.b_x[1:-1, None] * self.psi_ezx[1:-1, 1:-1]
            + self.c_x[1:-1, None] * dHy[:, 1:-1] / self.ds
        )
        self.psi_ezy[1:-1, 1:-1] = (
            self.b_y[1:-1, None] * self.psi_ezy[1:-1, 1:-1]
            + self.c_y[1:-1, None] * dHx[1:-1, :-1] / self.ds
        )

    def _update_jz(self):
        """ADE：∂J/∂t + νJ = ε0·ωp²·E（Crank-Nicolson 离散）。"""
        self.Jz = self.kp * self.Jz + self.bp * self.Ez

    def step(self):
        self._update_hx()
        self._update_hy()
        self._update_jz()
        self._update_ez()
        self.t += self.dt


def _ricker(t, fp, t0):
    """Ricker 子波（零均值宽带脉冲）。"""
    u = np.pi * fp * (t - t0)
    return (1.0 - 2.0 * u * u) * np.exp(-u * u)


def effective_eps_r(nx, ny, ic, jc, r_cells, eps_r, sub=8):
    """亚网格面积平均的等效介电常数。

    对每个 E_z 节点，统计其周围单位单元内落在介质圆内的面积占比，
    得到 eps_eff = 1 + (eps_r-1)*frac。可显著改善介质阶梯边界的
    有效半径误差（相比直接按节点中心二值赋值）。
    """
    if eps_r is None:
        return np.ones((nx, ny))
    coords = (np.arange(nx * sub) + 0.5) / sub - 0.5
    xx, yy = np.meshgrid(coords, coords, indexing="ij")
    frac = ((xx - ic) ** 2 + (yy - jc) ** 2 <= r_cells ** 2).astype(float)
    frac = frac.reshape(nx, sub, ny, sub).mean(axis=(1, 3))
    return 1.0 + (float(eps_r) - 1.0) * frac


def _build_material(nx, ny, ic, jc, ds, radius, r_cells, pec=True,
                    eps_r=None, plasma_omega_p=None, plasma_nu=None,
                    plasma_region="cylinder", plasma_core_radius=None):
    """构造目标材料分布：介电常数 / 等离子体参数 / PEC 掩模。"""
    yy, xx = np.mgrid[0:ny, 0:nx]
    circle = (xx - ic) ** 2 + (yy - jc) ** 2 <= r_cells ** 2
    eps_arr = np.ones((nx, ny))
    wp = np.zeros((nx, ny))
    nuv = np.zeros((nx, ny))
    pec_mask = None
    if eps_r is not None:
        eps_arr = effective_eps_r(nx, ny, ic, jc, r_cells, eps_r)
    if plasma_omega_p is not None:
        w = float(plasma_omega_p)
        v = float(plasma_nu if plasma_nu is not None else 0.0)
        if plasma_region == "shell":
            rc = int(round(
                float(plasma_core_radius if plasma_core_radius is not None
                      else radius * 0.5) / ds))
            core = (xx - ic) ** 2 + (yy - jc) ** 2 <= rc ** 2
            wp[circle & ~core] = w
            nuv[circle & ~core] = v
            pec_mask = core
        else:
            wp[circle] = w
            nuv[circle] = v
    elif pec:
        pec_mask = circle
    return eps_arr, wp, nuv, pec_mask


def dilate_mask(mask, k):
    """4-邻域形态学膨胀 k 次（用于任意几何目标的共形等离子体壳）。"""
    m = np.asarray(mask, dtype=bool)
    for _ in range(k):
        m = (m | np.roll(m, 1, 0) | np.roll(m, -1, 0)
             | np.roll(m, 1, 1) | np.roll(m, -1, 1))
    return m


def simulate_cylinder_rcs(
    radius=0.10,
    f_peak=3e9,
    freqs=(2e9, 3e9, 4e9),
    cells_per_lambda=20,
    pml=12,
    tf_margin=45,
    contour_margin=8,
    nsteps=520,
    source_offset=40,
    kappa_max=10.0,
    pec=True,
    eps_r=None,
    plasma_omega_p=None,
    plasma_nu=None,
    plasma_region="cylinder",
    plasma_core_radius=None,
    plasma_shell_cells=4,
    target_geometry=None,
    target_yaw=0.0,
    snapshot_step=300,
):
    """PEC 圆柱 TMz 散射仿真，返回双站 RCS 与电场快照等。

    入射平面波沿 +x 方向传播；观察角 phi=0 为前向（+x），
    phi=180 为背向（-x）。
    """
    ds = C0 / (f_peak * cells_per_lambda)
    dt = 0.99 * ds / (C0 * np.sqrt(2.0))
    r_model = target_geometry.max_radius if target_geometry is not None else radius
    r_cells = int(round(r_model / ds))

    half = pml + tf_margin + r_cells + contour_margin + 5
    nx = ny = 2 * half
    ic = jc = nx // 2
    if target_geometry is not None:
        # 任意几何目标：亚网格面积占比 -> PEC 或介质
        frac = rasterize_mask(
            lambda x, y: target_geometry.sample(x, y, yaw_deg=target_yaw),
            nx, ny, ds, ic, jc, sub=6)
        core = frac > 0.5
        if plasma_omega_p is not None:
            # 共形等离子体壳：核外一圈（膨胀核 - 核），核保持 PEC
            shell = dilate_mask(core, int(plasma_shell_cells)) & ~core
            eps_arr = np.ones((nx, ny))
            wp_arr = np.zeros((nx, ny))
            nuv_arr = np.zeros((nx, ny))
            wp_arr[shell] = float(plasma_omega_p)
            nuv_arr[shell] = float(plasma_nu if plasma_nu is not None else 0.0)
            pec_mask = core
        elif eps_r is not None:
            eps_arr = 1.0 + (float(eps_r) - 1.0) * frac
            wp_arr = np.zeros((nx, ny))
            nuv_arr = np.zeros((nx, ny))
            pec_mask = None
        else:
            eps_arr = np.ones((nx, ny))
            wp_arr = np.zeros((nx, ny))
            nuv_arr = np.zeros((nx, ny))
            pec_mask = core
    else:
        # 标准圆柱：PEC / 介质 / 等离子体（或组合）
        eps_arr, wp_arr, nuv_arr, pec_mask = _build_material(
            nx, ny, ic, jc, ds, radius, r_cells, pec=pec, eps_r=eps_r,
            plasma_omega_p=plasma_omega_p, plasma_nu=plasma_nu,
            plasma_region=plasma_region, plasma_core_radius=plasma_core_radius)
    grid = TMzFDTD2D(nx, ny, ds, dt, pml=pml, kappa_max=kappa_max,
                     eps_r=eps_arr, omega_p=wp_arr, nu=nuv_arr)

    i0 = pml + tf_margin          # TF 区域左边界（Ez 列）
    i1 = nx - 1 - i0              # TF 区域右边界
    j0, j1 = i0, i1
    k_src = i0 - source_offset    # 一维入射阵列中的源位置

    # ---------- 一维入射波阵列（含 CPML），用于 TF/SF 注入 ----------
    kap1, b1, c1 = cpml_profile(nx, pml, ds, dt, kappa_max=kappa_max)
    e_inc = np.zeros(nx)
    h_inc = np.zeros(nx)
    psi_e = np.zeros(nx)
    psi_h = np.zeros(nx)

    # ---------- NFFF 采样轮廓 ----------
    ic0 = ic - (r_cells + contour_margin)
    ic1 = ic + (r_cells + contour_margin)
    jc0 = jc - (r_cells + contour_margin)
    jc1 = jc + (r_cells + contour_margin)

    h_i, h_j, e1i, e1j, e2i, e2j = [], [], [], [], [], []
    xc, yc, Jc, Mxc, Myc, vert = [], [], [], [], [], []
    for j in range(jc0, jc1 + 1):                       # 右竖边 n=+x
        h_i.append(ic1); h_j.append(j)
        e1i.append(ic1); e1j.append(j); e2i.append(ic1 + 1); e2j.append(j)
        xc.append((ic1 + 0.5) * ds); yc.append(j * ds)
        Jc.append(1.0); Mxc.append(0.0); Myc.append(1.0); vert.append(True)
    for j in range(jc0, jc1 + 1):                       # 左竖边 n=-x
        h_i.append(ic0 - 1); h_j.append(j)
        e1i.append(ic0 - 1); e1j.append(j); e2i.append(ic0); e2j.append(j)
        xc.append((ic0 - 0.5) * ds); yc.append(j * ds)
        Jc.append(-1.0); Mxc.append(0.0); Myc.append(-1.0); vert.append(True)
    for i in range(ic0 + 1, ic1):                       # 上横边 n=+y
        h_i.append(i); h_j.append(jc1)
        e1i.append(i); e1j.append(jc1); e2i.append(i); e2j.append(jc1 + 1)
        xc.append(i * ds); yc.append((jc1 + 0.5) * ds)
        Jc.append(-1.0); Mxc.append(-1.0); Myc.append(0.0); vert.append(False)
    for i in range(ic0 + 1, ic1):                       # 下横边 n=-y
        h_i.append(i); h_j.append(jc0 - 1)
        e1i.append(i); e1j.append(jc0 - 1); e2i.append(i); e2j.append(jc0)
        xc.append(i * ds); yc.append((jc0 - 0.5) * ds)
        Jc.append(1.0); Mxc.append(1.0); Myc.append(0.0); vert.append(False)

    h_i = np.array(h_i); h_j = np.array(h_j)
    e1i = np.array(e1i); e1j = np.array(e1j)
    e2i = np.array(e2i); e2j = np.array(e2j)
    xc = np.array(xc); yc = np.array(yc)
    Jc = np.array(Jc); Mxc = np.array(Mxc); Myc = np.array(Myc)
    vert = np.array(vert)
    ncell = len(xc)

    freqs = tuple(freqs)
    nf = len(freqs)
    J_ph = np.zeros((ncell, nf), dtype=complex)
    Mx_ph = np.zeros((ncell, nf), dtype=complex)
    My_ph = np.zeros((ncell, nf), dtype=complex)
    E_inc_ph = np.zeros(nf, dtype=complex)

    t0_src = 1.2 / f_peak
    ez_snap = None
    contour_residual = None
    peak_incident_field = 0.0

    # ---------- 主时间步进循环 ----------
    for n in range(nsteps):
        t = (n + 1) * dt  # 本时间步结束时刻（E 场时间层）

        # --- H 半时间步：1D 与 2D 交错更新，保持时间对齐 ---
        dE = e_inc[1:] - e_inc[:-1]
        h_inc[:-1] += (dt / MU0) * (dE / (ds * kap1[:-1]) + psi_h[:-1])
        psi_h[:-1] = b1[:-1] * psi_h[:-1] + c1[:-1] * dE / ds
        grid._update_hx()
        grid._update_hy()

        # H 的 TF/SF 修正（使用时间 n 的 e_inc）
        grid.Hx[i0:i1 + 1, j0 - 1] += (dt / (MU0 * ds)) * e_inc[i0:i1 + 1]
        grid.Hx[i0:i1 + 1, j1] -= (dt / (MU0 * ds)) * e_inc[i0:i1 + 1]
        grid.Hy[i0 - 1, j0:j1 + 1] -= (dt / (MU0 * ds)) * e_inc[i0]
        grid.Hy[i1 + 1, j0:j1 + 1] += (dt / (MU0 * ds)) * e_inc[i1]

        # Drude 等离子体电流（ADE，J 在 n+1/2，用 E^n）
        grid._update_jz()

        # --- E 时间步：1D 与 2D 交错更新 ---
        dH = h_inc[1:] - h_inc[:-1]
        e_inc[1:-1] += (dt / EPS0) * (
            dH[:-1] / (ds * kap1[1:-1]) + psi_e[1:-1]
        )
        psi_e[1:-1] = b1[1:-1] * psi_e[1:-1] + c1[1:-1] * dH[:-1] / ds
        e_inc[k_src] += _ricker(t, f_peak, t0_src)
        peak_incident_field = max(peak_incident_field, float(abs(e_inc[ic])))
        grid._update_ez()

        # E 的 TF/SF 修正（使用时间 n+1/2 的 h_inc）
        grid.Ez[i0, j0:j1 + 1] -= (dt / (EPS0 * ds)) * h_inc[i0 - 1]
        grid.Ez[i1 + 1, j0:j1 + 1] += (dt / (EPS0 * ds)) * h_inc[i1]

        # PEC 边界
        if pec_mask is not None:
            grid.Ez[pec_mask] = 0.0

        # NFFF DFT 采样
        hval = np.where(vert, grid.Hy[h_i, h_j], grid.Hx[h_i, h_j])
        ezval = 0.5 * (grid.Ez[e1i, e1j] + grid.Ez[e2i, e2j])
        J = Jc * hval
        Mx = Mxc * ezval
        My = Myc * ezval
        for fi in range(nf):
            w = np.exp(1j * 2.0 * np.pi * freqs[fi] * t) * dt
            # H 场采样时刻比 E 场早 dt/2，补回半时间步相位（与 M 对齐）
            w_h = w * np.exp(-1j * np.pi * freqs[fi] * dt)
            J_ph[:, fi] += J * w_h
            Mx_ph[:, fi] += Mx * w
            My_ph[:, fi] += My * w
            E_inc_ph[fi] += e_inc[ic] * w

        if n == snapshot_step:
            ez_snap = grid.Ez.copy()

        grid.t = t

    # 轮廓上残余场（用于判断 DFT 是否收敛）
    contour_residual = float(np.max(np.abs(ezval)))

    # ---------- 由频域等效电流合成远场 RCS ----------
    phi_deg = np.linspace(0.0, 360.0, 721)
    phi = np.deg2rad(phi_deg)
    sigma_fdtd = {}
    for fi, f in enumerate(freqs):
        k = 2.0 * np.pi * f / C0
        phase = np.exp(
            -1j * k * (xc[:, None] * np.cos(phi)[None, :]
                       + yc[:, None] * np.sin(phi)[None, :])
        )
        # 远场合成（DFT 共轭相位量约定）：
        #   E_z^s ∝ ∫ [J_z + (M_x sinφ - M_y cosφ)/η0] e^{-jk r̂·r'} dl
        I = np.sum(
            (
                J_ph[:, fi, None]
                + (
                    Mx_ph[:, fi, None] * np.sin(phi)[None, :]
                    - My_ph[:, fi, None] * np.cos(phi)[None, :]
                ) / ETA0
            )
            * phase
            * ds,
            axis=0,
        )
        sigma_fdtd[f] = (k / 4.0) * ETA0 ** 2 * np.abs(I) ** 2 / np.abs(E_inc_ph[fi]) ** 2

    info = dict(
        ds=ds, dt=dt, nx=nx, ny=ny, radius=radius, r_cells=r_cells,
        pml=pml,
        i0=i0, i1=i1, j0=j0, j1=j1, ic=ic, jc=jc,
        ic0=ic0, ic1=ic1, jc0=jc0, jc1=jc1, nsteps=nsteps,
        contour_residual=contour_residual,
        peak_incident_field=peak_incident_field,
        normalized_contour_residual=(
            contour_residual / peak_incident_field
            if peak_incident_field > 0.0 else float("inf")
        ),
    )
    return dict(
        sigma_fdtd=sigma_fdtd, phi_deg=phi_deg, ez_snap=ez_snap,
        pec_mask=pec_mask, info=info, freqs=freqs,
        J_ph=J_ph, Mx_ph=Mx_ph, My_ph=My_ph, E_inc_ph=E_inc_ph,
        xc=xc, yc=yc,
    )
