# 图表资产地图（45 图）

> 用途：写作时按章节取图；每张图标注章节归属与在文中的作用（证据/示意）。
> 口径：fig1-40 为 2D TMz（RCS 为 2D 单位长度 dB·m）；fig41-45 为 3D PO。

## 第 2 章 方法（实现/示意图）

| 图 | 文件 | 章节 | 作用 |
|---|---|---|---|
| fig1 | fig1_pml_absorption.png | 2.1/3.1 | CPML 吸收性能证据 |
| fig2 | fig2_dielectric_reflection.png | 2.3/3.1 | 介质平板反射解析对照 |
| fig3 | fig3_ez_snapshot.png | 2.1 | FDTD Ez 场快照示意 |
| fig4 | fig4_rcs_polar.png | 2.2/3.1 | PEC 圆柱 RCS 极坐标 vs Mie |
| fig5 | fig5_rcs_freq.png | 2.2/3.1 | PEC 圆柱 RCS 频响 vs Mie |
| fig6 | fig6_dielectric_rcs.png | 2.2/3.1 | 介质圆柱 RCS vs 解析 |
| fig7 | fig7_plasma_slab.png | 2.3/3.1 | Drude 等离子体平板透射/反射 |
| fig8 | fig8_plasma_cylinder_rcs.png | 2.3/3.1 | 等离子体圆柱 RCS |

## 第 4 章 结果与讨论

| 图 | 文件 | 章节 | 作用 |
|---|---|---|---|
| fig9 | fig9_plasma_sheath_rcs.png | 4.1/4.10 | 鞘套包覆圆柱 RCS 规律 |
| fig10 | fig10_drone_model.png | 4.3 | 无人机简化几何 |
| fig11 | fig11_drone_snapshot.png | 4.3 | 无人机场快照示意 |
| fig12 | fig12_drone_rcs.png | 4.3 | 无人机 RCS |
| fig13 | fig13_drone_mono_vs_yaw.png | 4.3 | RCS 随偏航角 |
| fig14 | fig14_plasma_slab_sweep.png | 4.1 | 平板透射系数 vs fp（三区） |
| fig15 | fig15_sheath_rcs_vs_fp.png | 4.1 | 鞘套 RCS vs fp |
| fig16 | fig16_sheath_rcs_vs_nu.png | 4.1 | 鞘套 RCS vs ν |
| fig17 | fig17_sheath_rcs_heatmap.png | 4.1 | fp×ν 热图 |
| fig18 | fig18_real_case_71km.png | 4.2 | 71 km 文献工况对照 |
| fig19 | fig19_microdoppler_single_rotor.png | 4.3 | 单旋翼微多普勒时频图 |
| fig20 | fig20_microdoppler_quadrotor.png | 4.3 | 四旋翼微多普勒 |
| fig21 | fig21_microdoppler_estimation.png | 4.3 | 闪烁频率估计验证 |
| fig22 | fig22_recognition_confusion.png | 4.4 | 识别混淆矩阵 |
| fig23 | fig23_recognition_features.png | 4.4 | 7 维特征分布 |
| fig24 | fig24_recognition_learning.png | 4.4 | 学习曲线 |
| fig25 | fig25_recognition_snr.png | 4.4 | 识别率 vs SNR 鲁棒性 |
| fig26 | fig26_sheath_microdoppler.png | 4.5 | 鞘套复合回波微多普勒 |
| fig27 | fig27_recognition_vs_sheath.png | 4.5 | 透过鞘套识别退化 |
| fig28 | fig28_time_varying_sheath.png | 4.6 | 时变鞘套回波 |
| fig29 | fig29_recognition_vs_fmod.png | 4.6 | 识别率 vs 调制频率 |
| fig30 | fig30_hrrp_false_target.png | 4.7 | HRRP 色散/假目标 |
| fig31 | fig31_hrrp_recognition.png | 4.7 | HRRP 识别退化 |
| fig32 | fig32_recognition_surface.png | 4.8 | fp×ν×SNR 三维曲面 |
| fig33 | fig33_hrrp_timevarying.png | 4.9 | 时变鞘套×HRRP 首验 |
| fig34 | fig34_drone_plasma_shell.png | 4.10 | FDTD 共形壳包覆无人机 |
| fig35 | fig35_fusion_comparison.png | 4.11 | 多特征融合对比 |
| fig36 | fig36_statistics_errorbars.png | 4.12 | MC 统计误差棒 |
| fig37 | fig37_convergence.png | 4.13 | 网格分辨率收敛 |
| fig38 | fig38_layered_sheath.png | 4.14 | 分层鞘套 TMM 敏感性 |
| fig39 | fig39_layered_recognition.png | 4.15 | 分层修正识别率 MC |
| fig40 | fig40_snr_matched_control.png | 4.16 | SNR 匹配对照（核心证据） |

## 第 4 章 3D 扩展（fig41-45）

| 图 | 文件 | 章节 | 作用 |
|---|---|---|---|
| fig41 | fig41_po3d_sphere.png | 4.17 | 3D PO vs Mie 可行性 |
| fig42 | fig42_drone3d_mesh.png | 4.18 | 3D 无人机三角网格 |
| fig43 | fig43_drone3d_rcs.png | 4.18 | 3D RCS-偏航序列 |
| fig44 | fig44_drone3d_recognition.png | 4.19 | 3D RCS 序列识别 |
| fig45 | fig45_drone3d_fluctuation.png | 4.19 | 噪声模型稳健性 |

## 关键证据图（答辩优先）

- fig14-17：三区非单调规律（创新点②）
- fig18：71 km 文献工况对照（真实口径锚点）
- fig26-27：组合场景退化曲线（创新点③）
- fig33：时变鞘套×HRRP 组合首验
- fig38-39：分层/RMS 真实口径修正
- fig40：SNR 匹配对照（退化归因核心证据）
- fig44：3D 一致性扩展（注意：一致性推断，非匹配对照）
