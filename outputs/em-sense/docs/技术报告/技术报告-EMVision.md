# EMVision（电磁慧眼）技术报告（草稿骨架）

> 阶段 4 起点：先搭骨架 + 定图表清单，再逐节填充。
> 每节标注了数据/图/代码来源，填充时直接取用。

## 摘要（草稿）

面向低空小目标的探测识别需求，本文从零实现了一套"电磁仿真 + 智能识别"
工具链：以二维 TMz 时域有限差分（FDTD）求解器为核心，用 PEC/介质/等离子体
圆柱的 Mie 级数解析解完成严格验证（RCS 中位误差 <1 dB），在此基础上实现
Drude 等离子体鞘套建模、无人机目标几何建模与旋翼微多普勒回波模型；
通过电子密度/碰撞频率参数扫描得到鞘套对 RCS 影响的"三区非单调"规律，
并用文献真实工况（类 HTV-2，71 km）完成定量对照；最后以微多普勒特征
实现旋翼叶片数分类（纯 NumPy 两层 MLP，测试准确率 92.3%，SNR=5 dB 时
仍达 93.3%），形成"物理建模 → 数值验证 → 规律发现 → 智能识别"完整链路。

关键词：FDTD；等离子体鞘套；RCS；微多普勒；目标识别

## 1 绪论

### 1.1 研究背景与意义
- 低慢小无人机威胁 + 高超飞行器等离子体鞘套（黑障/雷达探测）；
- 计算电磁学（FDTD）适合时域宽带、复杂色散介质；
- 仿真数据驱动的智能识别（实测数据稀缺）。

### 1.2 文献综述（共 27 篇：等离子体 15 + 微多普勒/识别 12）
1. 等离子体鞘套电磁特性（5 篇）：曹伯威/董畅/王召迎/毛鸿昌/欧阳文冲
   —— 要点见 `docs/论文要点与工程借鉴.md`；
2. 微多普勒（4 篇）：刘鲁涛/何佳婕/姚璐/张建隆
   —— 要点见 `docs/论文要点与工程借鉴-微多普勒与识别.md`；
3. HRRP 与稀疏重建（2 篇）：陈婷/董行；
4. 深度学习识别（4 篇）：周玉军/李洋/张永权/罗娇。

### 1.3 本文工作与章节安排
- 第二章 方法；第三章 验证；第四章 结果与讨论；第五章 结论与展望。

## 2 方法

### 2.1 2D TMz FDTD 求解器（src/fdtd2d.py）
- Yee 网格 + Courant 稳定条件（Δt=0.99Δs/(c√2)）；
- CPML 吸收边界（σ 渐变剖面，界面 0 → 外边界最大，-40 dB 设计）；
- TF/SF 平面波注入（1D 辅助阵列 + 时间对齐）；
- 近场-远场变换（NFFF）：轮廓等效电磁流 + DFT + 远场合成。

### 2.2 解析验证基准（src/bessel.py, src/mie_cylinder.py）
- 纯 NumPy 贝塞尔（Miller 递推 / 积分表示）；
- PEC / 介质 / 等离子体（复参数）圆柱 Mie 级数。

### 2.3 Drude 等离子体 ADE（src/fdtd_plasma.py, src/fdtd2d.py）
- 色散模型 εr(ω)=1-ωp²/(ω²+iων)；
- ADE：∂J/∂t + νJ = ε0ωp²E，Crank-Nicolson 离散；
- 1D 平板 T/R 解析解（Airy 平板公式）验证。

### 2.4 目标几何建模（src/target_geometry.py）
- X 形四旋翼：机身/机臂/旋翼，亚网格面积占比栅格化，偏航旋转。

### 2.5 旋翼微多普勒模型（src/micro_doppler.py）
- 叶片积分回波 s_nm(t)=L·sinc[2πLp(t)/λ]·exp(-j4π[R_n+0.5Lp(t)]/λ)；
- 点散射子瞬时频率验证；STFT 时频分析；闪烁/梳状间隔参数估计。

### 2.6 识别方法（src/recognition_data.py, src/recognition.py）
- 7 维可解释特征（闪烁频率/带宽/包络统计/频谱熵/直流占比）；
- 纯 NumPy Softmax 回归 + 两层 MLP（手写反向传播、动量）；
- 分层划分 + z-score 标准化 + 混淆矩阵。

## 3 验证

### 3.1 验证汇总表（数据来源：tests/ 与进度记录）
| 模块 | 验证对象 | 结果 |
|---|---|---|
| 1D FDTD | CPML 吸收 | -47 dB |
| 1D FDTD | 介质反射 | 误差 1.9% |
| 2D FDTD | PEC 圆柱 RCS vs Mie（2-4 GHz） | 中位 0.41~0.58 dB |
| 2D FDTD | 介质圆柱（εr=4） | 中位 0.89 dB（3 GHz） |
| 1D 等离子体 | 平板 T/R vs Airy | T 0.08 dB / R 0.46 dB |
| 2D 等离子体 | 圆柱 RCS vs 复参数 Mie | 中位 <1 dB |
| 微多普勒 | 点散射子瞬时频率 | 误差 0.000% |
| 微多普勒 | 闪烁频率 / 梳状间隔 | = M·f_rot（0% 误差） |
| 识别 | 叶片数分类（测试集 300） | Softmax 87.0% / MLP 92.3% |

### 3.2 误差来源分析
- 阶梯 PEC/介质边界、数值色散、NFFF 轮廓采样；
- 介质体有效半径敏感（亚网格平均改善）；
- 高 fp 倏逝场需 ≥2~3 网格/趋肤深度（失稳案例：900 dB）。

## 4 结果与讨论

### 4.1 等离子体鞘套参数扫描：三区非单调规律（fig14-17，data/sweep_plasma_results.*）
- 透明区（fp<f）→ 截止吸收区（fp≈f，最深 -28.7 dB）→ 反射主导区（fp>f，增强 ~6 dB）；
- ν 增大 → 吸收增强（真实范围单调下降）；
- 网格分辨率经验（45 cells/λ vs 30 cells/λ）。

### 4.2 文献真实工况对照（fig18，data/real_case_71km.json）
- 董畅 71 km（fp=9.5 GHz, ν=2.4 GHz）@6 GHz：RCS=-6.04 dB·m，增强 3.88 dB；
- 61 km（fp=2.6 THz）→ 完全反射主导平台。

### 4.3 无人机 RCS 与微多普勒（fig10-13, fig19-21）
- 偏航角 RCS 方向图（0°/90° 对称、45° 峰值）；
- 单旋翼验证 + 四旋翼时频图 + 转速估计。

### 4.4 AI 识别（fig22-25，data/recognition_dataset.npz）
- 叶片数分类基线：混淆矩阵、特征散点、学习曲线；
- 鲁棒性：准确率 vs SNR（MLP 在 5 dB 仍 93.3%）；
- 物理歧义：高速 2 叶片 ↔ 低速 4 叶片。

### 4.5 创新方向 A：鞘套 × 旋翼微多普勒（fig26-27）
- 复合回波：s_plasma(t) = T(f0)²·s_rotor(t)，窄带近似；
- 闪烁频率对鞘套衰减稳健（200 Hz 不变）；
- "透过鞘套识别"退化：71 km（18.2 dB）仍 92%，41.5 dB 时 48.7%——
  主因是有效信噪比挤压而非特征失真（查新确认 27 篇文献无此组合场景）。

### 4.6 创新方向 C：时变鞘套 × 微多普勒（fig28-29）
- fp(t) 正弦波动 → T(t)² 时变；τ_c≈1/f_mod（李小平 2025）；
- 反直觉：波动 20 Hz~5 kHz 识别率全程 92~99%——闪烁频率特征对
  乘性时变调制稳健（包络 FFT 峰位不变）；
- 结论：识别退化主因是静态衰减挤压信噪比，而非时变调制本身。

### 4.7 距离像域：HRRP 色散效应与识别退化（fig30-31）
- 宽带散射中心 + 逐频点色散 T(f)²；静态鞘套衰减 17 dB（fp=9.5）、
  PSLR -42→-39 dB（显著假目标需时变，见 4.6）；
- 识别：峰值计数 97%→18.7%、原始 MLP 87.5%→31%；
- 对比结论：HRRP（相位相干）敏感 vs 微多普勒（包络）稳健 → 融合动机。

### 4.8 识别率三维曲面：fp × ν × SNR（fig32）
- 105 工况（7×5×3，每格 450 样本 MLP）；
- fp≤8 GHz 97~100%；fp=9.5 GHz 出现 SNR 依赖；fp≥12 GHz 全失效；
- 失效区平均衰减 41/47/56 dB（SNR=5/10/20）——边界随有效 SNR 移动，
  与衰减等值线（10/20/30/40 dB 投影）重合；
- 数据 `data/recognition_surface.npz`。

### 4.9 时变鞘套 × HRRP：三角空白首验（fig33）
- 逐频点时变建模（频率扫描期间 fp(t) 波动）；
- f_mod=5 kHz：PSLR -39.2→-0.9 dB（假目标增强 38 dB，复现时变假目标）；
- 特征对比：HRRP 识别 53%→13% vs 微多普勒 93~100%；
- 结论：时变鞘套对相位相干特征（HRRP）破坏远大于包络特征（微多普勒），
  多特征融合是自然方案。

### 4.10 全波验证：FDTD 共形壳包覆无人机（fig34）
- 复核补缺：FDTD 支持任意几何 PEC 核 + 共形等离子体壳；
- 共形壳 RCS 稳定在裸机（4.3）与不透明 PEC 外边界（10.9）之间，
  不随 fp 崩塌；解析"平板 T²"在高 fp 预测崩塌——模型边界诚实披露。

### 4.11 多特征融合：互补性成立，但拼接融合会被损坏通道拖累（fig35）
- 四分类（叶片数×散射中心数）：微多普勒→叶片数（稳健），
  HRRP→散射中心数（敏感）；
- 无鞘套：融合 78.5% > 微多普勒 54.2% > HRRP 40.3%；
- 71 km 鞘套：HRRP 崩到 25.0%，微多普勒 54.2% 稳健，
  拼接融合 42.4% 反被拖累 → 需要可靠性加权/决策级融合。

### 4.12 Monte-Carlo 统计（fig36）
- 叶片数分类（8 次）：Softmax 87.5±2.4%、MLP 91.2±2.5%；
- 透过鞘套（6 次）：0/8/9.5/12 GHz → 99.2±0.7 / 99.2±0.8 /
  95.9±1.1 / 51.3±3.4%；
- 融合（6 次）：无鞘套 76.7±3.3%（互补收益显著）；鞘套下 48.6±5.4%
  ≈ 微多普勒 48.4±3.4%——收益被抹平，需要可靠性加权融合。

### 4.13 网格分辨率研究（fig37）
- PEC/等离子体圆柱 RCS 误差 vs cells/λ（3 频点平均，边距按波长缩放）；
- 误差平台 0.4~0.9 dB，阶梯近似非单调（需共形边界）。

### 4.14 分层鞘套模型（fig38）
- ABCD 转移矩阵 TMM（单层与 Airy 一致）；NASA RAMC 形态剖面；
- 均匀峰值高估衰减 3-4 倍（6 GHz：42.8 vs 11.3 dB）；
  均匀 RMS ≈ 分层（11.1 vs 11.3 dB）——修正此前保守假设。

## 5 结论与展望

- 结论：完整链路可行；鞘套对可探测性"双刃剑"；可解释特征 + 浅层网络
  在低信噪比下已有实用基线。
- 展望：HRRP/SAR 像分类、1D-CNN 对比、多参数反演（王召迎扩展）、
  时变等离子体、多目标跟踪（DLSTM+RCS）。

## 附录 A 图表清单（当前 25 图）
| 图 | 内容 | 来源脚本 |
|---|---|---|
| fig1-2 | PML/介质 1D 验证 | demo_1d.py |
| fig3-5 | 2D 散射/RCS 验证 | demo_2d_rcs.py |
| fig6 | 介质圆柱 RCS | demo_dielectric.py |
| fig7 | 等离子体平板 T/R | demo_plasma.py |
| fig8-9 | 等离子体圆柱/鞘套 RCS | demo_plasma2d.py |
| fig10-13 | 无人机模型/散射/偏航 | demo_drone.py |
| fig14-17 | fp/ν 参数扫描 | demo_plasma_sweep.py |
| fig18 | 真实工况对照 | demo_real_case.py |
| fig19-21 | 微多普勒 | demo_micro_doppler.py |
| fig22-24 | 识别基线 | demo_recognition.py |
| fig25 | 识别鲁棒性 | demo_recognition_robustness.py |
| fig26 | 鞘套×旋翼复合回波 | demo_sheath_microdoppler.py |
| fig27 | 透过鞘套识别退化 | demo_sheath_microdoppler.py |
| fig28 | 时变鞘套 T(t)² 与时频图 | demo_time_varying_sheath.py |
| fig29 | 识别率 vs 波动频率 | demo_time_varying_sheath.py |
| fig30 | HRRP 假目标现象/PSLR | demo_hr_profile.py |
| fig31 | HRRP 识别率 vs fp | demo_hr_profile.py |
| fig32 | 识别率 fp×ν×SNR 曲面 | demo_recognition_3d.py |
| fig33 | 时变鞘套×HRRP | demo_hr_timevarying.py |
| fig34 | FDTD 共形壳包覆无人机 | demo_drone_plasma.py |
| fig35 | 多特征融合对比 | demo_fusion.py |
| fig36 | Monte-Carlo 统计误差棒 | demo_statistics.py |
| fig37 | 网格分辨率研究 | demo_convergence.py |
| fig38 | 分层鞘套 TMM | demo_layered_sheath.py |

## 附录 B 复现说明

```bash
python tests/test_bessel.py
python tests/test_fdtd1d.py
python tests/test_rcs.py
python tests/test_plasma.py
python tests/test_drone.py
python tests/test_sweep.py
python tests/test_micro_doppler.py
python tests/test_recognition.py
# 成果图
python scripts/demo_1d.py
python scripts/demo_2d_rcs.py
python scripts/demo_dielectric.py
python scripts/demo_plasma.py
python scripts/demo_plasma2d.py
python scripts/demo_drone.py
python scripts/demo_plasma_sweep.py
python scripts/demo_real_case.py
python scripts/demo_micro_doppler.py
python scripts/demo_recognition.py
python scripts/demo_recognition_robustness.py
python scripts/demo_sheath_microdoppler.py
python scripts/demo_time_varying_sheath.py
python scripts/demo_hr_profile.py
python scripts/demo_recognition_3d.py
python scripts/demo_hr_timevarying.py
python scripts/demo_drone_plasma.py
python scripts/demo_fusion.py
python scripts/demo_statistics.py
python scripts/demo_convergence.py
python scripts/demo_layered_sheath.py
```

## 附录 C 文献列表

见 `docs/论文要点与工程借鉴.md`、`docs/论文要点与工程借鉴-微多普勒与识别.md`
末尾的引用格式与要点（共 27 篇）。
