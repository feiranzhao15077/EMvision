# 证据银行（evidence bank）

> 纪律：每个数字必须能溯源到源码 / 测试 / data 缓存 / 实测运行。
> 2026-08-15 对本表 E1-E8 做了实测复算（脚本输出见会话记录）。

| 编号 | 数字/事实 | 来源（可复现路径） | 写入章节 |
|---|---|---|---|
| E1 | CPML 吸收：3 GHz 峰值脉冲经 80 层 PML 后残余 -47.6 dB（设计目标 -40 dB） | 实测 `src/fdtd1d.run_pml_absorption(nsteps=1600)`；test_fdtd1d 断言 < -40 | 2.1 / 3.1 |
| E2 | 介质半空间反射：实测 0.3396 vs Fresnel 理论 0.3333（εr=4，差 0.0063 < 0.02） | 实测 `run_dielectric_reflection()` | 2.1 / 3.1 |
| E3 | 空场 Huygens 抵消：最大等效 RCS -21.2 dB（修正 H 半时间步相位后） | 实测 `simulate_cylinder_rcs(pec=False, freqs=(3e9,), nsteps=520)`；test_rcs 断言 < -15；进度记录：相位修正使 -13→-21 dB | 2.1 |
| E4 | PEC 圆柱 vs Mie：中位绝对误差 0.41 / 0.58 / 0.54 dB（2/3/4 GHz，r=0.10 m，20 cell/λ） | 实测（本会话复算）；test_rcs 断言 < 1.5 dB | 2.2 / 3.1 |
| E5 | Drude 等离子体圆柱 vs Mie：中位误差 0.96 / 0.54 / 0.48 dB（4/6/8 GHz，ωp=2π·5 GHz，ν=2π·2 GHz，30 cell/λ） | 实测（本会话复算）；test_rcs 断言 < 2.0 dB | 2.2 / 3.1 |
| E6 | 1D 平板 T/R：FDTD vs Airy 解析中位误差 0.017 dB（T）/ 0.14 dB（R）；能量检查 T+R 最大 0.910（≤1） | 实测 `simulate_plasma_slab(ωp=2π·5 GHz, ν=2π·1 GHz, d=0.02 m, 2-11 GHz 19 点, nsteps=1800)`；test_plasma | 2.3 / 3.1 |
| E7 | 3D PEC 球 Mie 光学定理：C_ext=C_sca 相对偏差最大 1.4e-16（ka=1,3,10,30） | 实测 `src/mie3d.cross_sections`；test_mie3d 断言 < 1e-9 | 2.2 / 4.17 |
| E8 | 微多普勒三验证：叶尖最大瞬时频率误差 0.0%；2 叶片闪烁频率=梳状间隔=200 Hz=M·f_rot | 实测 `src/micro_doppler`（35 GHz，FS=200 kHz）；test_micro_doppler 断言 <1%/2%/2% | 2.5 / 3.1 |
| E9 | 四旋翼默认构型：偏移 0.205 m、叶长 0.060 m、2 叶、转速 100 Hz、机身 1.0、叶片 0.08、θ=45/135/225/315°、r0=100 m、β=π/3 | `src/micro_doppler.quadrotor_echo` 默认参数（与 DroneModel 一致） | 2.5 |
| E10 | 数据集协议：载频 {10,24,35} GHz、转速 [60,120] Hz、叶长 [0.05,0.12] m、β∈[30°,90°]、r0∈[50,200] m、SNR∈[5,30] dB、t=0.05 s、FS=200 kHz、默认 500/类、80/20 划分、z-score | `src/recognition_data.generate_dataset` 默认参数 | 2.6 / 4.4 |
| E11 | 分类器超参：Softmax(lr=0.3, epochs=200, batch=64, momentum=0.9)；MLP(hidden=48, lr=0.08, epochs=300, batch=64, momentum=0.9, He 初始化) | `src/recognition.py` 类默认值 | 2.6 |
| E12 | 复合回波 s=T(f0)²·s_rotor；fp=0 真空恒等式 T=e^{+jk0d}；fp↑ 衰减↑且高 fp>40 dB；闪烁频率在 12 GHz 仍 200 Hz | `src/sheath_microdoppler.py`；test_sheath_microdoppler | 2.7 / 4.5 |
| E13 | 统计口径：MC 8 次×750（叶片）、6 次×250（鞘套）、6 次×120（融合）；CI 正态近似 1.96·SD/√n，n=6-8，未做正态性检验；t(n-1) 修正量级见 4.12 | 技术报告 2.8 骨架 + data/recognition_stats.json（ci_method 字段） | 2.8 / 4.12 |
| E14 | 单位约定：FDTD ADE 的 ωp/ν 为 rad/s；解析入口为 Hz 并内部 ×2π；RCS 为 2D 单位长度（dB·m） | README 踩坑记录 + 技术报告骨架；test_plasma/test_drone_plasma/test_sweep 交叉验证 | 2.1 / 2.3 |
| E15 | 网格收敛：PEC 20 cell/λ 与等离子体 30 cell/λ 均 <1.5 dB（3 频点平均） | test_convergence（_run_pec/_run_plasma） | 3.1 / 4.13 |
| E16 | 2D 无人机单站 RCS：6 GHz 偏航 0° 为 1.39 dB·m；偏航 0°/90° 差 0.0 dB | 实测 simulate_cylinder_rcs(DroneModel, 20 cell/λ, nsteps=700) | 4.3 |
| E17 | HRRP 峰值计数识别率：97.0%（fp=0/8）→ 51.0%（9.5）→ 18.7%（12/14）；HRRP-MLP 87.5→45.0→32.5→30.8；干净/穿鞘主峰 -7.1/-24.1 dB、PSLR -40.5/-39.2 dB | 实测 demo_hr_profile 协议复算（SNR=30，seed 同脚本） | 4.7 |
| E18 | 曲面失效统计：fp≥12 GHz 共 9/30 格失效；失效格平均衰减 50.8/47.4/56.1 dB（SNR=5/10/20，n=2/5/2）；fp=9.5 识别率 48.9%~98.9% | 实测 data/recognition_surface.npz 复算 | 4.8 |
| E19 | 分层衰减对比：6 GHz 峰值/分层/RMS=42.8/11.3/11.1 dB；10 GHz=18.2/4.4/3.0 dB | 实测 ramc_like_profile（exp=3.5，20 层）复算 | 4.14 |
| E20 | 方向 A 单次识别率：9.5 GHz 92.0%、12 GHz 48.7%（固定噪声 SNR=10，250/类，hidden=32） | 实测 demo_sheath_microdoppler 协议复算 | 4.5 |

## 待补证据（后续章节填充时录入）

- 4.x 各节数字：data/*.json 缓存逐条对账后录入本表。
- 识别 MC 数字（92.7±1.9% 等）：data/recognition_stats.json。
