# EMVision（电磁慧眼）技术报告（草稿）

> 阶段 4：第 2 章（方法）正文已填充（2026-08-15，数字经实测复核），
> 第 1/3/4/5 章正文待全文展开。
> 2026-08-12 审稿修复轮已并入：识别链路固定种子、fig33 可复现、
> fig34 碰撞频率单位统一（2π·2 GHz）、新增 SNR 匹配对照（fig40）、
> 分层剖面敏感性（fig38 阴影带）、fig39 改为 MC、71 km 基准分离
> 几何/等离子体、2D RCS 单位显式声明、双口径（均匀峰值保守上限 /
> 分层与 RMS 真实口径）与查新表述收窄。所有关键数字有数据缓存。

## 摘要

面向低空小目标的探测识别需求，本文从零实现了一套"电磁仿真 + 智能识别"
工具链：以二维 TMz 时域有限差分（FDTD）求解器为核心，用 PEC 与等离子体
圆柱的 Mie 级数解析解完成严格验证（RCS 中位误差 <1 dB；介质圆柱在
3 GHz 为 0.89 dB，2/4 GHz 为 2.6~2.8 dB，阶梯边界为已知难点），
在此基础上实现 Drude 等离子体鞘套建模、无人机目标几何建模与旋翼
微多普勒回波模型。参数扫描得到鞘套对 RCS 的"三区非单调"定量图
（透明区、截止吸收区、反射主导区，凹陷需 fp≲f 且碰撞频率足够大），
并用文献真实工况（类 HTV-2，71 km）完成参数输入保真性对照。所有
RCS 为 2D TMz 单位长度量（dB·m），与三维整机结果只做定性对照。
最后以微多普勒特征实现旋翼叶片数分类（纯 NumPy 两层 MLP，单次
91.3%，Monte-Carlo 92.7±1.9%；SNR=5 dB 独立评估（与基线不同数据集
配置）为 94.6%），
并给出"透过鞘套识别"的退化边界：SNR 匹配对照（fig40，MC n=6）证明退化
由有效信噪比挤压决定，标量色散不额外破坏特征；在分层/RMS 真实
口径下，高电子密度工况的识别鲁棒性显著高于均匀峰值保守估计。
查新表明，在已读 36 篇 CNKI 文献 + 国际库检索（IEEE/Elsevier/MDPI/
arXiv 等）范围内，未见"鞘套 × 旋翼微动目标识别"的组合场景；相邻工作
（旋转高超目标微多普勒参数提取、尾迹等离子体 RCS/微多普勒实验、DRCS
统计特征分类、时变鞘套 ISAR/脉冲内回波建模）已披露并做差异定位
（查新记录 #8）。全链路形成"物理建模 → 数值验证 → 规律定量化 →
智能识别"完整闭环。

关键词：FDTD；等离子体鞘套；RCS；微多普勒；目标识别；2D TMz

## 1 绪论

### 1.1 研究背景与意义
- 低慢小无人机威胁 + 高超飞行器等离子体鞘套（黑障/雷达探测）；
- 计算电磁学（FDTD）适合时域宽带、复杂色散介质；
- 仿真数据驱动的智能识别（实测数据稀缺）。

### 1.2 文献综述（共 36 篇：等离子体线 18 + 微多普勒/识别/RCS 线 18）
1. 等离子体鞘套电磁特性（5 篇）：曹伯威/董畅/王召迎/毛鸿昌/欧阳文冲
   —— 要点见 `docs/论文要点与工程借鉴.md`；
2. 微多普勒（4 篇）：刘鲁涛/何佳婕/姚璐/张建隆
   —— 要点见 `docs/论文要点与工程借鉴-微多普勒与识别.md`；
3. HRRP 与稀疏重建（2 篇）：陈婷/董行；
4. 深度学习识别（4 篇）：周玉军/李洋/张永权/罗娇。
5. RCS 测量/计算/序列识别（5 篇）：王瑶瑶/黄勇/田鹤/赵腾飞/丁晓东；
6. 等离子体包覆散射与 PO 边界（4 篇）：张宝贤/张艳艳/李岳锋/张琼杰。

查新口径：36 篇为 CNKI 定向检索（判读记录见 `docs/创新方向调研.md`）；
国际库检索已完成两层——① 网页定向检索（2026-08-15，查新记录 #8，
IEEE Xplore/Elsevier/MDPI/arXiv）；② CrossRef/arXiv API 正式检索
（2026-08-15，查新记录 #9，报告存档 docs/查新记录9-正式API检索-2026-08-15.md）。
结论表述为"已读 36 篇 CNKI + 国际库检索范围内未发现组合场景"，不作绝对
空白断言；相邻工作须在引言逐条披露并差异定位（最终措辞【待 Pro 定稿】）。

### 1.3 本文工作与章节安排
- 第二章 方法；第三章 验证；第四章 结果与讨论；第五章 结论与展望。

项目全链路见图 1（Mermaid，图源 docs/项目流程图.md）。

```mermaid
flowchart TB
    accTitle: EMVision 全链路流程图
    accDescr: 从 2D FDTD 求解器与解析验证出发，经过鞘套规律、无人机微多普勒与 3D PO，到特征识别、机制验证与工程资产交付的完整链路

    subgraph solver ["⚙️ 求解器与解析验证"]
        fdtd2d["⚙️ 2D TMz FDTD 求解器"] --> nfff["🔍 NFFF 近远场变换"]
        nfff --> rcs2d["📊 2D RCS 计算"]
        mie["🔗 Mie 级数解析验证"] -->|"中位误差 <1 dB"| rcs2d
        ade_plate["⚙️ Drude ADE 1D 平板"]
    end

    subgraph sheath ["🔍 鞘套规律与工况"]
        sweep["🔍 fp/ν 参数扫描"] --> three["💡 三区非单调规律"]
        case71["🔗 71 km 文献对照"] -->|"几何/等离子体分离"| three
        tmm["🔧 分层 TMM 修正"] -->|"敏感性区间"| three
    end

    subgraph target ["🖥️ 目标与回波"]
        drone["🖥️ 无人机 2D 几何"] --> micro["⚙️ 旋翼微多普勒"]
        micro --> feats["📊 7 维特征提取"]
        drone3d["🖥️ 3D 无人机网格"] --> rcs3d["📊 3D PO RCS"]
    end

    subgraph recog ["🧠 智能识别"]
        mlp["🧠 纯 NumPy MLP"] --> mc["📊 MC 统计误差棒"]
        sheath_rec["🔍 透过鞘套识别"] --> dual["💡 双口径结论"]
        matched["🧪 SNR 匹配对照"] --> cause["💡 有效 SNR 挤压机制"]
        rcs3d -->|"3D 序列识别"| mc
    end

    subgraph verify ["🛡️ 验证与特征域"]
        hrrp["📊 HRRP 距离像"] --> asym["💡 相位相干 vs 包络"]
        asym --> fusion["🔗 多特征融合"]
        shell["🛡️ 共形壳全波验证"]
    end

    subgraph assets ["🗂️ 工程资产"]
        figs["🗂️ 45 图 / 15 缓存 / 22 测试"]
        review["🔍 四轮审稿闭环"]
        ppt["📚 复试 PPT"]
    end

    rcs2d --> drone
    rcs2d --> sweep
    ade_plate --> sweep
    rcs2d --> shell
    three --> sheath_rec
    micro --> matched
    feats --> mlp
    dual --> cause
    cause --> asym
    mc -.->|"证据支撑"| figs
    shell -.->|"证据支撑"| figs
    review --> ppt

    classDef physics_cls fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#1e3a5f
    classDef target_cls fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#3b0764
    classDef verify_cls fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#14532d
    classDef assets_cls fill:#f3f4f6,stroke:#6b7280,stroke-width:2px,color:#1f2937

    class fdtd2d,nfff,rcs2d,mie,ade_plate,sweep,three,case71,tmm physics_cls
    class drone,micro,feats,drone3d,rcs3d,mlp,mc,sheath_rec,dual,matched,cause target_cls
    class hrrp,asym,fusion,shell verify_cls
    class figs,review,ppt assets_cls
```

*图 1：EMVision 全链路流程图。六层结构从物理建模推进到工程交付，虚线表示证据支撑关系。*

## 2 方法

### 2.1 2D TMz FDTD 求解器（src/fdtd2d.py）

本报告的电磁仿真采用二维横磁（TMz）时域有限差分（FDTD）方法，求解器
以纯 NumPy 编写（src/fdtd2d.py）。电场分量 Ez 与磁场分量 Hx、Hy 按 Yee
网格交错排布，时间上电场与磁场交替半步更新；二维 Courant 稳定条件取

　　Δt = 0.99·Δs/(c√2)，

即时间步取理论稳定上限的 99%，在保证数值稳定的同时控制数值色散。空间
步长由峰值频率与每波长网格数决定：PEC/介质圆柱验证采用 20 cell/λ，
等离子体圆柱验证采用 30 cell/λ（Δs = c₀/(f_peak·N_λ)）。

吸收边界采用卷积完全匹配层（CPML）。电导率沿 PML 厚度按三次多项式剖面
σ(d) = σ_max·d³ 渐变（界面处为 0、外边界最大），并引入 κ 与 α 系数
（κ_max = 10，α_max = 0.05·2π·ε₀），设计反射系数 r₀ = 1e-4，标称 -40 dB。
一维实测中，3 GHz 峰值脉冲传播并进入 80 层 PML 后，残余场相对峰值
-47.6 dB，满足且优于 -40 dB 设计目标（test_fdtd1d）。

平面波注入采用总场/散射场（TF/SF）技术：沿入射方向运行一条带 CPML 的
一维辅助阵列（与二维网格共用同一套 CPML 系数），由 Ricker 子波激励
（峰值频率 f_peak、时延 t₀ = 1.2/f_peak），每个时间步在总场区域边界施加
电场与磁场修正项，实现平面波注入并保持时间层对齐。为检验该注入与
近场-远场变换的 Huygens 自洽性，设置空场域（无目标）运行，理想情况下
远场输出应为 0；实测最大等效 RCS 为 -21.2 dB，处于低数值噪声电平
（test_rcs 的判据为 < -15 dB）。其中对 H 场采样时刻早于 E 场 Δt/2 的问题，
在 DFT 累积时补偿 e^(-iπfΔt) 相位，使等效电流与等效磁流时间对齐——
该修正使空场抵消从 -13 dB 量级改善至 -21 dB 量级。

近场-远场变换（NFFF）在包围目标的矩形轮廓上采样等效电流 J 与等效磁流
M（H 场取半格位置），经 DFT 在指定频率累积频域等效流后合成远场：

　　σ(φ) = (k/4)·η₀²·|I(φ)|² / |E_inc|²，

其中 I(φ) 由轮廓上的等效流与远场方向因子积分得到。RCS 按 721 点方位角
（0°–360°）输出，φ=0 为前向、φ=180 为背向。

**单位约定**：二维 TMz 的 RCS 为单位长度量 σ=(4/k₀)|f(φ)|²，量纲为长度
（dB·m，相对 1 m），与三维 RCS（dBsm）不同，二者仅作定性对照；全文
RCS 数字均为 2D TMz 口径，涉及三维时单独标注。

### 2.2 解析验证基准（src/bessel.py, src/mie_cylinder.py）

为给 FDTD 提供独立解析基准，贝塞尔函数与圆柱 Mie 级数均以纯 NumPy 实现
（src/bessel.py、src/mie_cylinder.py），不依赖 SciPy。实现要点：第一类
贝塞尔函数 J_n(x) 在大参数下用 Miller 下递推（以 J₀+2ΣJ₂ₖ=1 归一化）、
小参数（x<1）用幂级数；第二类 Y₀、Y₁ 由积分表示经复合 Simpson 求积
（40000/400000 个节点）得到，Y_n(n≥2) 用对 Y 稳定的上递推；复参数
J_n(z) 采用幂级数逐项递推（避免大阶乘中间量溢出，项数按 |z| 自适应、
上限 2000），供有耗介质与等离子体的 Mie 解使用。

圆柱 Mie 级数（TMz、e^(-iωt) 约定）覆盖三类目标：PEC 圆柱的散射系数为
c_n = -J_n(k₀a)/H_n^(1)(k₀a)，远场按正负阶配对 f(φ)=c₀+2Σc_n·cos(nφ)
合成，σ=(4/k₀)|f|²；无耗介质圆柱由边界连续条件解出 c_n；等离子体圆柱
用 Drude 复介电常数 εr(ω)=1-ωp²/(ω²+iων) 取主分支折射率 m=√εr 代入。
级数截断阶数取 n_max = x + 10√x + 15。

验证结果（与 FDTD 逐方位角比较、取中位绝对 dB 误差，本报告实测）：PEC
圆柱（半径 0.10 m，2/3/4 GHz，20 cell/λ）为 0.41 / 0.58 / 0.54 dB；
Drude 等离子体圆柱（ωp=2π·5 GHz、ν=2π·2 GHz，4/6/8 GHz，30 cell/λ）为
0.96 / 0.54 / 0.48 dB；无耗介质圆柱（εr=4）的阶梯边界精度较低，以中位
误差 < 3.5 dB 作为冒烟判据。

三维解析锚点由 src/mie3d.py 提供：PEC 球 Mie 级数在 ka=1、3、10、30 下
光学定理自校验 C_ext=C_sca 的相对偏差最大为 1.4×10⁻¹⁶（机器精度量级），
作为第 4 章 3D 高频（PO）路线的解析基准。

### 2.3 Drude 等离子体 ADE（src/fdtd_plasma.py, src/fdtd2d.py）

等离子体鞘套用 Drude 色散模型描述：

　　εr(ω) = 1 - ωp²/(ω² + iων)，

其中等离子体频率 ωp 与碰撞频率 ν 均按 rad/s 传入。FDTD 中通过辅助微分
方程（ADE）实现色散介质的极化电流：

　　∂J/∂t + νJ = ε₀·ωp²·E，　∂E/∂t = (1/ε₀)(∇×H - J)。

时间离散采用 Crank-Nicolson 格式，更新系数为 kp=(1-νΔt/2)/(1+νΔt/2)、
bp=ε₀·ωp²·Δt/(1+νΔt/2)，即 J^(n+1)=kp·J^n+bp·E^(n+1/2)，该隐式格式对
碰撞频率 ν 无条件稳定。

一维平板透射/反射系数用 Airy 平板解析公式验证：取 ωp=2π·5 GHz、
ν=2π·1 GHz、厚度 20 mm，在 2–11 GHz 共 19 个频点上比较，FDTD
（40 cell/λ、1800 步）与解析解的透射/反射系数中位绝对误差分别为
0.017 dB 与 0.14 dB；有耗介质能量检查 T+R ≤ 1 成立（实测最大值
0.910）。该结果说明 ADE 离散与解析模型在宽频带内一致。

**单位约定**：FDTD ADE 的 ωp、ν 以 rad/s 传入（Hz 值须乘 2π）；解析
函数 slab_transmission / round_trip_atten_db 以 Hz 接收并在内部换算
rad/s。两套入口的换算一致性已由 test_drone_plasma、test_plasma、
test_sweep 交叉验证，防止 2π 与 1e9 类单位错误。

### 2.4 目标几何建模（src/target_geometry.py）

目标几何在 src/target_geometry.py 中定义。二维目标以解析采样函数描述，
经亚网格面积占比栅格化（rasterize_mask，每单元 6×6 子采样）转换为 FDTD
材料分布；圆柱类目标用 effective_eps_r（8×8 子采样）计算等效介电常数，
以改善介质阶梯边界的有效半径误差。

四旋翼无人机采用顶视 X 形构型（DroneModel）：机身半边长 0.045 m（圆角
半径 0.025 m）、机臂长 0.10 m（半宽 0.008 m）、旋翼盘半径 0.060 m，
模型最大半径约 0.265 m；支持绕 z 轴偏航旋转（偏航角 0°–90°）。任意
几何目标的共形等离子体壳由形态学膨胀构造：对核掩模做 k 次 4-邻域膨胀
再减去核（dilate_mask，默认 k=4），壳内填充等离子体参数、核保持 PEC。

### 2.5 旋翼微多普勒模型（src/micro_doppler.py）

旋翼回波采用刘鲁涛等（2025）的叶片积分时域模型。单个叶片上距转轴
l_P 的散射点瞬时距离为 R_P(t) = R_n + l_P·p(t)，其中
p(t) = sinβ·cos(2π f_n t + φ + α) 描述叶片旋转造成的径向投影变化；对
叶片长度积分得到基带回波：

　　s_nm(t) = L·sinc[2πL p(t)/λ]·exp(-j4π[R_n + 0.5L·p(t)]/λ)，

其中 L 为叶片长、λ 为载频波长、R_n 为旋翼中心到雷达的距离（包含旋翼
相对机体的位置调制）。多旋翼目标按各旋翼回波叠加。该模型有三个可由
解析式验证的量：最大微多普勒 f_d,max = 4π f_n L sinβ/λ；多普勒带宽
B = 8π f_n L sinβ/λ = 2·f_d,max；包络闪烁频率与频谱梳状间隔均为
M·f_n（M 为叶片数）。

验证结果（载频 35 GHz、采样率 200 kHz，test_micro_doppler）：叶尖点
散射子最大瞬时频率与理论值相对误差 < 1%（实测 0.0%）；2 叶片旋翼的
闪烁频率与梳状间隔均精确等于 200 Hz = 2×100 Hz（M·f_rot，判据
< 2%）；四旋翼回波时频图的多普勒范围与理论值同量级（25% 容差冒烟
验证）。四旋翼默认构型（与 DroneModel 参数一致）：旋翼偏移 0.205 m、
叶长 0.060 m、2 叶片、转速 100 Hz、机身幅度 1.0、叶片幅度 0.08、
旋翼方位角 45°/135°/225°/315°。

### 2.6 识别方法（src/recognition_data.py, src/recognition.py）

识别特征为 7 维可解释特征（src/recognition_data.py）：包络闪烁频率
（≈M·f_rot，kHz）、多普勒带宽（正频侧 -40 dB 支撑，kHz）、包络均值、
包络标准差、包络峰度、频谱熵（正频功率归一化）与直流能量占比（机身/
静态散射占比）。特征的选择与文献中可解释的微多普勒量对齐。

数据集协议：每类目标对应不同叶片数的旋翼（2/3/4 叶），参数随机抽样——
载频 ∈ {10, 24, 35} GHz、转速 ∈ [60, 120] Hz、叶长 ∈ [0.05, 0.12] m、
俯仰角 β ∈ [30°, 90°]、距离 ∈ [50, 200] m、SNR ∈ [5, 30] dB，叠加复
高斯白噪声；信号时长 0.05 s、采样率 200 kHz。默认每类 500 样本，按
80/20 分层划分，z-score 标准化（仅用训练集统计量）。

分类器为纯 NumPy 实现（src/recognition.py），不依赖 scikit-learn/torch：
SoftmaxRegression（线性 softmax + 交叉熵，批量梯度下降：lr=0.3、
epochs=200、batch=64、动量 0.9）作为基线；MLP 为单隐藏层 48 神经元
（ReLU）+ softmax，He 初始化（标准差 √(2/d)、√(2/h)），手写反向传播
与动量 SGD（lr=0.08、epochs=300、batch=64、动量 0.9）。评价指标包括
准确率、混淆矩阵与学习曲线。

**可复现性**：数据生成、训练/测试划分、噪声叠加（add_noise 使用传入
的随机数生成器）与模型初始化全部固定种子；数据集以 npz 归档并记录
meta 与种子，可逐位复现。

### 2.7 复合回波与模型边界（src/sheath_microdoppler.py）

创新方向 A 的复合回波模型在窄带近似下把鞘套作用表示为标量往返因子：

　　s_plasma(t) = T(f₀)²·s_rotor(t)，

其中 T(f₀) 为 1D Drude 平板的单程透射复系数（Airy 解析公式，2.3 节
已验证），平方表示波束往返两次穿越鞘套；往返衰减定义为
-10·log₁₀(|T|⁴) dB。物理一致性检查（test_sheath_microdoppler）：fp=0
时 T=e^(+jk₀d)（幅度为 1，仅含传播相位，真空恒等式成立）；fp 增大时
往返衰减单调增大且高 fp 时超过 40 dB；标量衰减不改变闪烁频率（12 GHz
工况下仍为 200 Hz）。

时变鞘套（方向 C）将电子密度建模为 fp(t) = fp₀·(1 + m·sin2πf_mod·t)，
复合回波为 s(t) = T(t)²·s_rotor(t)；信道相干时间 τ_c ≈ 1/f_mod
（参照李小平等 2025 的实验结论）。分层非均匀剖面用 ABCD 转移矩阵
（layered_transmission）计算正入射透射系数，单层时与平板公式完全重合
（见 4.14 节）。

**模型边界**：本模型假设正入射、平板在前、窄带、均匀剖面。共形包覆壳
场景必须用 FDTD 全波（4.10 节显示高 fp 时 RCS 不崩塌，与平板预测相反）；
分层剖面用 TMM；宽带信号的逐频点相位色散见 4.7/4.9 节。

### 2.8 统计口径与可复现性

全部数据为仿真生成：旋翼参数（转速、叶长、俯仰角、载频、距离、相位）
按给定种子随机抽样，噪声为复高斯白噪声。Monte-Carlo 重复是同一协议下
不同种子的独立模型运行（技术重复），不是独立物理实验。样本量定义：
叶片分类基线 1500 样本（500/类，80/20 划分，测试 300）；MC 叶片分类
8 次 × 750 样本（250/类）；透过鞘套与多特征融合 MC 各 6 次（250/类、
120/类）；三维曲面（105 工况）与方向 C 为单次运行。

汇总约定：识别率报告 mean±SD（跨种子运行），误差棒为 SD；95% CI 采用
正态近似（1.96·SD/√n，n=6~8，未做正态性检验，见 recognition_stats.json
的 ci_method 字段）；n<10 时 t 分布区间略宽（如叶片 MLP 在 n=8 时
t(7)=2.365 对应的 95% CI 约 91.1~94.3，比正态近似每侧宽约 0.3 pp，
见 4.12 节）。配对比较（多特征融合三通道）在同一种子下生成，配对差以
mean±SD 报告；鞘套下"融合-微多普勒"配对差 = +0.2±6.0（n=6），区间覆盖
0，结论表述为"收益被抹平（无法排除 ±11 个百分点以内的差异）"，不作
显著性措辞。三维曲面为探索性扫描，失效阈值 acc<0.5 预先固定，未做
多重比较校正。

可复现性：数据生成、划分、模型初始化种子固定；关键数字均有 data/ 下的
JSON 缓存；运行环境为 Python 3.12 + numpy + matplotlib（不使用
scipy/sklearn/torch）。

## 3 验证

### 3.1 验证汇总表（数据来源：tests/ 与 data/ 缓存）
| 模块 | 验证对象 | 结果 |
|---|---|---|
| 1D FDTD | CPML 吸收 | -47 dB |
| 1D FDTD | 介质反射 | 误差 1.9% |
| 2D FDTD | PEC 圆柱 RCS vs Mie（2-4 GHz） | 中位 0.41~0.58 dB |
| 2D FDTD | 介质圆柱 εr=4（2/3/4 GHz） | 中位 2.80 / 0.89 / 2.61 dB |
| 1D 等离子体 | 平板 T/R vs Airy | T 0.08 dB / R 0.46 dB |
| 2D 等离子体 | 圆柱 RCS vs 复参数 Mie | 中位 <1 dB（0.48~0.96） |
| 分层 TMM | ABCD 转移矩阵 vs Airy 单层 | 误差 <1e-8 |
| 微多普勒 | 点散射子瞬时频率 | ≤1%（频率分辨率限制，固定参数 0.000%） |
| 微多普勒 | 闪烁频率 / 梳状间隔 | = M·f_rot（200 Hz，0% 误差） |
| 识别 | 叶片数分类（测试集 300） | 单次 Softmax 90.0% / MLP 91.3% |
| 识别 | 叶片数分类 MC（8 次） | Softmax 89.2±1.8% / MLP 92.7±1.9% |

### 3.2 误差来源分析
- 阶梯 PEC/介质边界、数值色散、NFFF 轮廓采样；
- 介质体有效半径敏感（亚网格平均改善）；
- 高 fp 倏逝场需 ≥2~3 网格/趋肤深度（失稳案例：900 dB）；
- 网格分辨率研究（fig37）：阶梯近似误差平台 0.4~0.9 dB，非单调。

## 4 结果与讨论

### 4.1 等离子体鞘套参数扫描：三区非单调定量图（fig14-17，data/sweep_plasma_results.*）
- 透明区（fp<f）→ 截止吸收区（fp≲f 且 ν 足够大时凹陷，最深 -28.7 dB
  @ fp=4 GHz, ν=8 GHz）→ 反射主导区（fp>f；低碰撞频率 ν≲1 GHz 时
  平台 -3~-5 dB·m，相对裸核 -9.92 dB·m 增强约 6 dB；ν 增大平台降至
  约 -8~-9 dB·m）；
- ν 增大 → 吸收增强（0.2~8 GHz 真实范围内单调下降，最大降幅约 19 dB）；
- 全部 RCS 为 2D 单位长度量；45 cells/λ。三区结构在董畅/董文双等
  文献中已有定性表述，本文贡献是 2D 全场 FDTD 的**定量验证与参数映射**。

### 4.2 文献真实工况对照（fig18，data/real_case_71km.json）
- 董畅 71 km（fp=9.5 GHz, ν=2.4 GHz）共形壳 FDTD @6 GHz：
  RCS=-6.04 dB·m；
- 基准分离：5 cm 裸 PEC 核 -9.92 dB·m，同外径 10 cm PEC -5.66 dB·m。
  相对裸核增强 3.88 dB，其中同外径几何增强 +4.26 dB，等离子体净效应
  -0.38 dB——"增强"主要来自外径变大，必须分开表述；
- 该对照性质为"文献参数输入 → 自研仿真"的保真性对照，不是对董畅
  RCS 结果的复现验证；
- 61 km（fp=2.6 THz）为按高 fp 反射主导平台的物理外推，未仿真；
  fp=2.6 THz 数值来源为董畅论文类 HTV-2 驻点线流场数据
  （docs/论文要点与工程借鉴.md"关键数据"表），答辩可溯源。

### 4.3 无人机 RCS 与微多普勒（fig10-13, fig19-21）
- 偏航角 RCS 方向图（0°/90° 对称、45° 峰值）；
- 单旋翼验证 + 四旋翼时频图 + 转速估计（2D 单位长度口径）。

### 4.4 AI 识别（fig22-25，data/recognition_dataset.npz）
- 叶片数分类基线（单次 seed=0）：Softmax 90.0%、MLP 91.3%；
- Monte-Carlo（8 次）：Softmax 89.2±1.8%、MLP 92.7±1.9%
  （95% CI 91.3~94.0），数字可逐位复现；
- 鲁棒性（固定 SNR 独立评估，每点 1200 样本）：SNR=5 dB 时 MLP 94.6%；
  该配置与基线数据集（混合 SNR）不同，不做直接数值比较；
- 物理歧义：高速 2 叶片 ↔ 低速 4 叶片（M·f 歧义）。

### 4.5 创新方向 A：鞘套 × 旋翼微多普勒（fig26-27, fig39-40）
- 复合回波：s_plasma(t) = T(f0)²·s_rotor(t)，窄带平板近似（边界见 2.7）；
- 闪烁频率对鞘套幅度衰减稳健（200 Hz 不变）；
- "透过鞘套识别"退化（均匀峰值平板口径，保守上限）：71 km（18.2 dB）
  单次 92%、MC 95.9±1.1%；fp=12 GHz（41.5 dB）单次 48.7%、
  MC 51.3±3.4%；
- 双口径修正：分层/RMS 为真实口径，fig39 MC 显示 fp=12 GHz 分层
  99.3±0.7%、RMS 99.0±0.6%——"高 fp 失效"是均匀峰值近似下的保守
  下限，不是普遍结论；
- 机制归因（fig40，SNR 匹配对照，MC n=6）：鞘套条件与等有效信噪比干净
  条件识别率总体重合（平均绝对差 0.012±0.004；fp≤12 GHz 各点 95% CI
  覆盖 0；fp=14 GHz 两条件均跌至随机附近，配对差 +3.1±2.4 pp、CI
  不覆盖 0，方向为鞘套侧不劣于匹配侧），证明退化由有效信噪比挤压决定，
  标量色散不额外破坏特征；
- 查新：已读 36 篇 CNKI + 国际库检索范围内未见组合场景（查新记录 #8/#9）；
  相邻工作已披露（Qian-Xia 2015 旋转高超微多普勒、Petervari 2026 尾迹
  等离子体 RCS/微多普勒实验、Bian 2020 DRCS 分类、Tang 2020 桨叶数奇偶
  识别、Sheleg 2026 叶片编码识别、时变鞘套 ISAR/脉冲内回波线）。

### 4.6 创新方向 C：时变鞘套 × 微多普勒（fig28-29）
- fp(t)=fp0·(1+m·sin2πf_mod·t) → T(t)² 时变；τ_c≈1/f_mod（李小平 2025）；
- 波动 20 Hz~5 kHz 识别率全程 92~99%（单次运行，MC 未重跑该组）；
- 机制：闪烁频率特征提取自包络 FFT 峰位，乘性时变调制不改变峰位；
  识别退化主因是静态衰减挤压信噪比（4.5），而非时变调制本身。

### 4.7 距离像域：HRRP 色散效应与识别退化（fig30-31）
- 静态鞘套：主峰衰减 17 dB（-7.1→-24.1 dB）、PSLR -40.5→-39.2 dB
  （显著假目标需时变，见 4.9）；
- 识别退化（SNR=30 dB，单次）：峰值计数 97.0%→51.0%（fp=9.5）→
  18.7%（fp=12/14）；原始 MLP 87.5%→45.0%→32.5%→30.8%；
- 对比结论：HRRP（相位相干）敏感 vs 微多普勒（包络）稳健 → 融合动机。

### 4.8 识别率三维曲面：fp × ν × SNR（fig32）
- 105 工况（fp 7 × ν 5 × SNR 3，每格 450 样本，80/20 划分训练 360/
  测试 90，单次 seed=0，失效定义为识别率 <0.5），数据
  `data/recognition_surface.npz` + meta JSON；
- 分档结果：fp≤6 GHz 98~100%；fp=8 GHz 97~99%（低 SNR/高 ν 一格
  85.6%）；fp=9.5 GHz 出现明显 SNR 依赖（48.9%~98.9%）；fp≥12 GHz
  跌至随机附近（fp=12 为 46.7%~61.1%，fp=14 为 45.6%~55.6%），
  按 acc<0.5 定义约半数格失效，并非"全失效"；
- 失效区平均衰减 41.0/47.4/56.1 dB（SNR=5/10/20，fp=12 衰减
  37.6~41.7 dB、fp=14 52.2~61.1 dB），边界随有效 SNR 平移，与
  衰减等值线（10/20/30/40 dB）重合。

### 4.9 时变鞘套 × HRRP：已读范围内首验（fig33）
- 逐频点建模：频率扫描期间 fp(t) 波动，每个频点看到不同透射系数；
- f_mod=5 kHz：PSLR -39.2→-0.9 dB（假目标增强 38.3 dB，在模型中
  再现赵东生描述的时变假目标现象）；
- 特征对比：HRRP 识别 53.3%→13.3%（单次）vs 微多普勒 93~100%（单次）。该对比的
  任务与 SNR 不同（HRRP 峰值计数 SNR=30 dB，微多普勒 MLP SNR=10 dB），
  属方向性对比；匹配的四分类对照见 4.11（fig35）；
- 指标说明：fig33(b) 的"目标邻域峰值变化"在目标 10 m±0.5 m 窗口内
  计算，f_mod≥1 kHz 时为负——时变鞘套在目标邻域产生强于静态主瓣的
  假目标（再聚焦），属真实物理；
- 数据缓存：data/hr_timevarying_results.json。

### 4.10 全波验证：FDTD 共形壳包覆无人机（fig34）
- 复核补缺：FDTD 支持任意几何 PEC 核 + 共形等离子体壳；
- 碰撞频率统一按 rad/s（2π·2 GHz）传入，与解析参考同物理条件；
- 结果（2D 单位长度，@6 GHz）：裸机 4.29 dB·m、fp=9.5 时 4.59、
  fp=12 时 5.03、不透明 PEC 外边界 10.86——共形壳 RCS 不随 fp 崩塌，
  介于裸机与不透明壳之间；解析"平板 T²"在高 fp 预测崩塌，
  对共形壳不适用（模型边界诚实披露）；
- 数据缓存：data/drone_plasma_shell.json。

### 4.11 多特征融合：互补性成立，拼接融合会被损坏通道拖累（fig35）
- 四分类（叶片数×散射中心数），SNR=20 dB；
- 单次：无鞘套 微多普勒 54.2%、HRRP 40.3%、拼接融合 78.5%；
  71 km 鞘套 微多普勒 54.2%（稳健）、HRRP 25.0%、融合 42.4%；
- MC（6 次）：无鞘套 76.7±3.3%，配对差 融合-微多普勒 +27.3±6.6
  （互补收益显著）；鞘套下 48.6±5.4 ≈ 微多普勒 48.4±3.4，配对差
  +0.2±6.0（收益被抹平）——需要可靠性加权/决策级融合；
- 微多普勒"稳健"指鞘套前后无显著变化（48.4~49.5%），注意四分类
  单通道存在约 50% 的信息上限，勿读成"高性能"。

### 4.12 Monte-Carlo 统计（fig36，data/recognition_stats.json）
- 叶片数分类（8 次，250/类）：Softmax 89.2±1.8%、MLP 92.7±1.9%
  （95% CI 91.3~94.0）；
- 透过鞘套（6 次，均匀峰值平板口径=保守上限）：0/8/9.5/12 GHz →
  99.2±0.7 / 99.2±0.8 / 95.9±1.1 / 51.3±3.4%；
- 融合（6 次，120/类）：无鞘套 76.7±3.3%；鞘套下 48.6±5.4 ≈
  微多普勒 48.4±3.4，配对差 +0.2±6.0（n=6，区间覆盖 0，表述为
  "收益被抹平"，见 2.8）；
- 全部链路固定种子，可逐位复现；95% CI 为正态近似（n=6~8，
  未做正态性检查，见 recognition_stats.json 的 ci_method；若用 t 分布，
  叶片 MLP n=8 时 t(7)=2.365 的 CI 约 91.1~94.3，比正态近似每侧宽约
  0.3 pp）。

### 4.13 网格分辨率研究（fig37）
- PEC/等离子体圆柱 RCS 误差 vs cells/λ（3 频点平均，边距按波长缩放）；
- 误差平台 0.4~0.9 dB，阶梯近似非单调（需共形边界）。

### 4.14 分层鞘套模型（fig38，data/layered_sensitivity.json）
- ABCD 转移矩阵 TMM（单层与 Airy 一致 <1e-8）；NASA RAMC 形态剖面；
- 均匀峰值高估衰减 3-4 倍（6 GHz：42.8 vs 11.3 dB；10 GHz：18.2 vs
  4.4 dB）；均匀 RMS ≈ 分层（6 GHz 11.1 vs 11.3 dB）；
- 剖面族敏感性：指数 2~5 × 层数 10~40，6 GHz 分层衰减 9.0~16.1 dB、
  10 GHz 3.6~5.9 dB——"RMS≈分层"在假设剖面族内成立，不宣称普适。

### 4.15 分层修正实验：识别率曲线右移（fig39，MC）
- 三种模型重跑"透过鞘套识别率 vs fp"（SNR=10 dB，6 次重复）：
  | fp 峰值 | 均匀峰值 | 均匀 RMS | 分层 TMM |
  |---|---|---|---|
  | 9.5 GHz | 18.2 dB / 95.9±1.1% | 3.0 dB / 99.2±0.5% | 4.4 dB / 99.0±0.6% |
  | 12 GHz | 41.5 dB / 51.3±3.4% | 5.5 dB / 99.0±0.6% | 9.1 dB / 99.3±0.7% |
  | 14 GHz | 61.0 dB / 55.8±2.9% | 9.5 dB / 99.3±0.7% | 14.6 dB / 98.1±1.0% |
- 结论：方向 A 的"高 fp 失效"是均匀峰值近似的保守下限；
  真实分层剖面下识别鲁棒性显著更高（数据 layered_recognition_stats.json）。

### 4.16 SNR 匹配对照（fig40，MC n=6，data/snr_matched_control.json）
- 设计：(a) 鞘套衰减 + 固定噪声（标称 SNR=10 dB）；
  (b) 无鞘套 + 噪声调到相同有效 SNR；
- MC 结果（n=6 次、mean±SD，与 fig36 同协议）：

  | fp | 鞘套条件 | 匹配条件 | 配对差（mean±SD） | 配对差 95% CI |
  |---|---|---|---|---|
  | 0 GHz | 99.2±0.7% | 99.1±0.7% | +0.1±0.2 pp | [-0.1, 0.3] |
  | 4 GHz | 99.1±0.7% | 99.2±0.7% | -0.1±0.2 pp | [-0.3, 0.1] |
  | 8 GHz | 99.2±0.8% | 99.2±0.8% | ≈0 | ≈0 |
  | 9.5 GHz | 95.8±0.9% | 95.3±0.9% | +0.4±1.5 pp | [-0.7, 1.6] |
  | 12 GHz | 52.3±3.3% | 51.7±3.3% | +0.7±3.2 pp | [-1.9, 3.2] |
  | 14 GHz | 54.3±5.2% | 51.2±5.2% | +3.1±2.4 pp | [1.2, 5.0] |

- 平均绝对差 0.012±0.004（逐运行 0.007~0.018）；判定标准为配对差
  是否落在 ±1 SD 内（第五轮审稿 R2-M1 修订）：
  fp≤12 GHz 各点 CI 覆盖 0，曲线重合成立；fp=14 GHz（衰减 61 dB，
  有效 SNR -51 dB，两条件均已跌至随机附近）配对差 CI 不覆盖 0，
  方向为鞘套侧不劣于匹配侧——未出现"色散额外破坏特征"的证据；
- 结论：识别退化由有效信噪比决定，标量色散不额外破坏特征——
  方向 A 的机制归因从相关性升级为对照支持；"曲线重合"按上述
  逐点偏差披露。

### 4.17 3D 高频散射可行性原型（fig41，data/po3d_sphere_results.json）
- 背景：无人机在 10~35 GHz 为电大目标，全波 3D FDTD 网格爆炸；
  工程上以高频近似（物理光学 PO）为标准做法。微多普勒模型本身已是
  3D 运动学，缺口在 3D 散射截面；
- 原型闭环：
  1. `src/mie3d.py`：PEC 球 Mie 精确解，光学定理 C_ext=C_sca
     相对差 <1e-9（ka=1/3/10/30）；
  2. `src/po3d.py`：UV 球三角网格 + 照亮区 PO 面片积分，与连续
     PO 积分一致（<0.1%）；
  3. 背向 RCS 对比（a=1 m）：ka=5/10/20/40 时 PO 相对 Mie 误差
     -2.0% / -1.8% / -0.1% / +1.4%，并随 ka 收敛到高频极限 πa²；
- 网格规则：λ/8 级面片（n_theta≈4ka）规则在球网格（160×240）上
  验证，可达 1~3% 精度；该规则针对平滑解析曲面，无人机图元网格
  （四旋翼 492 面片、固定翼 48 面片）不满足 λ/8 级几何离散，其面片
  相位由面内 32×32 子分积分补偿，几何保真度依赖图元构型（边界见 4.18）；
- 意义：3D PO 路线成立，后续实现 3D 无人机三角网格 RCS 方向图并
  接入识别管道，直接解决"2D vs 3D"模型边界（2.1）。

### 4.18 3D 无人机网格与 PO RCS（fig42-43，data/drone3d_rcs.json）
- `src/target3d.py`：解析图元组装的 3D 四旋翼三角网格（机身盒 +
  4 条 45° 机臂 + 4 电机 + 4 旋翼盘，272 顶点 / 492 面片），
  显式外向法向，支持偏航/俯仰/横滚；
- 网格校验：每个部件的面法向指向部件质心外侧（test_target3d.py）；
- PO 面片相位精度：大面片（≈5.6λ）用面内 32×32 子分积分
  （≈λ/5.7），避免质心相位高估镜面回波；平板正入射解析锚点
  σ=4πA²/λ²（test_po3d.py，<1e-6）；
- 背向 RCS（10 GHz，水平入射、垂直极化）：随偏航 -44.2~-10.7 dBsm，
  随俯仰 -27.5~-10.7 dBsm，量级符合小型四旋翼 X 波段范围，与文献
  无人机 RCS 实测/计算一致（黄勇等动态测量统计、王瑶瑶 MoM 计算、
  田鹤等 X 波段实测序列识别）；
- 简化披露：旋翼用实心盘近似（正入射会高估镜面），PO 为一阶近似，
  不含多次散射与边缘绕射；
- 固定翼网格披露（第五轮审稿 R1-M1）：固定翼为 4 个盒体图元，主翼是
  1 m×0.12 m 轴对齐平板，10 GHz 正入射平板镜面理论 RCS ≈ +23 dBsm，
  与缓存 wing 序列峰值 20.36 dBsm 吻合——该镜面闪光为网格构型伪影，
  不是固定翼目标物理特性；"量级符合文献"的结论仅对四旋翼类成立，
  fig44/45 中 wing 类的可区分性含该伪影成分；
- 下一步：3D 特征接入识别管道（5.3 等离子体 3D 化、5.4 识别）。

### 4.19 3D 等离子体因子与 RCS 序列识别（fig44，data/drone3d_recognition.json）
- 等离子体 3D 化（5.3）：均匀层往返因子 |T(f)|⁴（`po3d.plasma_roundtrip_factor`，
  与 2D 方向 A 同口径，窄带、平板在前近似）；口径说明（第五轮审稿
  R1-M2）：|T|⁴ 为均匀层保守上限，fig34 已证明平板 T² 对共形包覆壳
  不适用、高 fp 不崩塌，故 3D 退化曲线为保守口径下的原型结果，真实
  共形壳 3D 识别需全波/分层扩展（列入展望 5.5）；
- 3D 特征接入识别（5.4）：三类目标（四旋翼/固定翼/球）的 RCS-偏航序列
  （10 GHz，36 点）作为 36 维特征，叠加"固定噪声地板（-40 dBsm）"
  后训练 MLP；
- 结果（名义无鞘套 SNR 由目标峰值与噪声地板决定）：
  | fp (GHz) | 衰减 | 识别率（6 次重复 mean±std） |
  |---|---|---|
  | 0 | 0 dB | 100.0±0.0% |
  | 8 | 9.0 dB | 100.0±0.0% |
  | 9.5 | 18.2 dB | 99.4±0.6% |
  | 12 | 41.5 dB | 63.9±2.4% |
  | 14 | 61.0 dB | 37.6±4.6% |
- 结论：3D 侧的退化模式与 2D 方向 A 的机制一致——识别退化由有效
  信噪比挤压决定（fig40 匹配对照是该机制的强证据；本 3D 实验为
  一致性推断，非匹配对照）；均匀标量衰减本身不改变序列形状，
  只有叠加固定噪声地板后才产生退化（模型修正过程已记录在进度记录）；
- 简化披露：PO 一阶、旋翼实心盘、均匀层平板近似；识别率为 6 次重复
  mean±std（数据/划分/模型种子逐次变化），95% CI 按正态近似
  （n=6，见 drone3d_recognition.json 的 ci_method 字段）。
- 噪声模型稳健性（fig45，data/drone3d_fluctuation.json）：固定地板 /
  χ²（Swerling I）/ 对数正态（σ=0.5）三种协议下识别率退化趋势一致
  （fp=0/8/9.5/12/14 GHz → fixed 100/100/99.4±0.6/63.9±2.4/
  37.6±4.6%；χ² 100/100/99.6±0.4/66.5±2.9/44.9±4.3%；对数正态
  100/100/100.0±0.0/64.3±4.2/47.6±2.3%），结论对噪声模型稳健；
  χ²/对数正态建模参照黄勇等（2011）对无人机动态 RCS 的统计研究，
  与田鹤等（2025）RCS 序列统计识别的方法差异见 1.2。

## 5 结论与展望

- 结论：完整链路可行；鞘套对可探测性是"双刃剑"，但定量表述必须
  区分几何与等离子体效应、区分保守上限与真实口径；可解释特征 +
  浅层网络在低信噪比下已有实用基线；识别退化主因是有效信噪比挤压。
- 展望：HRRP/SAR 像分类、1D-CNN 对比、多参数反演（王召迎扩展）、
  时变等离子体、多目标跟踪（DLSTM+RCS）、共形壳 × 旋翼复合回波
  全波验证（当前 A/C 结论为平板窄带近似）、国际数据库查新。

## 附录 A 图表清单（当前 45 图，RCS 均 2D TMz 单位长度；fig41-45 为 3D）
| 图 | 内容 | 来源脚本 | 数据缓存 |
|---|---|---|---|
| fig1-2 | PML/介质 1D 验证 | demo_1d.py | - |
| fig3-5 | 2D 散射/RCS 验证 | demo_2d_rcs.py | - |
| fig6 | 介质圆柱 RCS | demo_dielectric.py | - |
| fig7 | 等离子体平板 T/R | demo_plasma.py | - |
| fig8-9 | 等离子体圆柱/鞘套 RCS | demo_plasma2d.py | - |
| fig10-13 | 无人机模型/散射/偏航 | demo_drone.py | - |
| fig14-17 | fp/ν 参数扫描 | demo_plasma_sweep.py | sweep_plasma_results.* |
| fig18 | 真实工况对照（几何/等离子体分离） | demo_real_case.py | real_case_71km.json |
| fig19-21 | 微多普勒 | demo_micro_doppler.py | - |
| fig22-24 | 识别基线 | demo_recognition.py | recognition_dataset.npz |
| fig25 | 识别鲁棒性 | demo_recognition_robustness.py | - |
| fig26 | 鞘套×旋翼复合回波 | demo_sheath_microdoppler.py | - |
| fig27 | 透过鞘套识别退化 | demo_sheath_microdoppler.py | - |
| fig28 | 时变鞘套 T(t)² 与时频图 | demo_time_varying_sheath.py | - |
| fig29 | 识别率 vs 波动频率 | demo_time_varying_sheath.py | time_varying_results.json |
| fig30 | HRRP 假目标现象/PSLR | demo_hr_profile.py | - |
| fig31 | HRRP 识别率 vs fp | demo_hr_profile.py | - |
| fig32 | 识别率 fp×ν×SNR 曲面 | demo_recognition_3d.py | recognition_surface.npz + meta |
| fig33 | 时变鞘套×HRRP | demo_hr_timevarying.py | hr_timevarying_results.json |
| fig34 | FDTD 共形壳包覆无人机 | demo_drone_plasma.py | drone_plasma_shell.json |
| fig35 | 多特征融合对比 | demo_fusion.py | fusion_results.json |
| fig36 | Monte-Carlo 统计误差棒 | demo_statistics.py | recognition_stats.json |
| fig37 | 网格分辨率研究 | demo_convergence.py | - |
| fig38 | 分层鞘套 TMM + 敏感性带 | demo_layered_sheath.py | layered_sensitivity.json |
| fig39 | 分层修正识别率（MC） | demo_layered_recognition.py | layered_recognition_stats.json |
| fig40 | SNR 匹配对照 | demo_snr_matched_control.py | snr_matched_control.json |
| fig41 | 3D PO vs Mie 可行性原型 | demo_po3d_sphere.py | po3d_sphere_results.json |
| fig42 | 3D 四旋翼三角网格 | demo_drone3d.py | drone3d_rcs.json |
| fig43 | 3D 无人机 PO RCS 方向图 | demo_drone3d.py | drone3d_rcs.json |
| fig44 | 3D 等离子体因子 + RCS 识别 | demo_drone3d_recognition.py | drone3d_recognition.json |
| fig45 | 3D 识别噪声模型稳健性 | demo_drone3d_recognition.py | drone3d_fluctuation.json |

## 附录 B 复现说明

测试（22 个测试文件；可运行项全绿，依赖 numpy+matplotlib）：

> 注：6 个含图测试（test_convergence / test_drone3d_recognition /
> test_fusion / test_hr_timevarying / test_layered_recognition /
> test_recognition_3d）在导入 demo 脚本时需要 matplotlib；依赖安装见
> requirements.txt（numpy+matplotlib）。
```bash
python tests/test_bessel.py
python tests/test_fdtd1d.py
python tests/test_rcs.py
python tests/test_plasma.py
python tests/test_drone.py
python tests/test_sweep.py
python tests/test_micro_doppler.py
python tests/test_recognition.py
# 其余见 tests/ 目录
```

成果图（26 个脚本）：
```bash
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
python scripts/demo_layered_recognition.py
python scripts/demo_snr_matched_control.py
python scripts/demo_po3d_sphere.py
python scripts/demo_drone3d.py
python scripts/demo_drone3d_recognition.py
```

可复现性说明：识别链路（数据/划分/模型）全部固定种子；关键数字均有
JSON 缓存（data/ 下 15 个）；fig33/34/35/39/41-45 由对应脚本直接再生。

## 附录 C 文献列表

见 `docs/论文要点与工程借鉴.md`、`docs/论文要点与工程借鉴-微多普勒与识别.md`
末尾的引用格式与要点（共 36 篇）。
