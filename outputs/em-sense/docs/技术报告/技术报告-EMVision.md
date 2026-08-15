# EMVision（电磁慧眼）技术报告（草稿）

> 阶段 4：第 2/3/4 章正文已填充（2026-08-15，数字经实测复核；
> 22 测试文件/61 项全绿），第 1/5 章正文待全文展开。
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

验证分四层进行：数值基础（吸收边界、注入自洽、贝塞尔函数）、求解器对
解析基准（Mie/Airy）、物理自洽性（退化极限、对称性、三区规律）、以及
模型层验证（微多普勒、HRRP、复合回波、识别管道、3D 高频）。全部 22 个
测试文件、61 项测试通过（含 tests/verify_claims.py 的 61 项证据链核验）。

**第一层：数值基础**

| 验证对象 | 方法与判据 | 实测结果 |
|---|---|---|
| CPML 吸收 | 1D FDTD，3 GHz 脉冲进入 80 层 PML，残余/峰值（判据 < -40 dB） | -47.6 dB |
| 介质分界面反射 | εr=4 半空间，实测反射幅度 vs Fresnel 理论（判据差 < 0.02） | 0.3396 vs 0.3333（相对差 1.9%） |
| 空场 Huygens 自洽 | 无目标 NFFF 输出应≈0（判据 < -15 dB） | -21.2 dB |
| 贝塞尔函数 | J_n/Y_n 对照标准参考值、朗斯基恒等式 | J < 1e-12，Y < 1e-9，朗斯基 < 1e-8 |

**第二层：求解器对解析基准**

| 验证对象 | 方法与判据 | 实测结果（中位绝对 dB 误差） |
|---|---|---|
| PEC 圆柱 RCS（2/3/4 GHz，20 cell/λ） | FDTD vs Mie（判据 < 1.5 dB） | 0.41 / 0.58 / 0.54 dB |
| 介质圆柱 RCS（εr=4，2/3/4 GHz） | FDTD vs Mie（判据 < 3.5 dB，阶梯边界） | 3.29 / 1.27 / 3.08 dB |
| Drude 等离子体圆柱（4/6/8 GHz，30 cell/λ） | FDTD vs 复参数 Mie（判据 < 2.0 dB） | 0.96 / 0.54 / 0.48 dB |
| 1D 等离子体平板 T/R（2–11 GHz 共 19 点） | FDTD vs Airy（判据 < 1.5 dB；能量 T+R ≤ 1） | T 0.017 dB / R 0.14 dB；T+R 最大 0.910 |
| 3D PEC 球 Mie | 光学定理 C_ext=C_sca（判据相对差 < 1e-9） | 1.4×10⁻¹⁶（ka=1,3,10,30） |

**第三层：物理自洽性**

| 验证对象 | 判据 | 结果 |
|---|---|---|
| 鞘套三区规律（test_sweep） | 透明区贴近裸机（±3 dB）；截止吸收区显著抑制（> 10 dB）；反射区增强（> +3 dB） | 全部满足 |
| 无人机 RCS 对称性（test_drone） | 镜像对称误差均值 < 2 dB；偏航 0°/90° 单站一致（< 1 dB） | 满足（4 重对称自洽） |
| 共形壳退化极限（test_drone_plasma） | fp=0 等离子体壳退化为真空，RCS 与裸机一致（< 0.5 dB） | 满足 |
| 分层 TMM（test_layered_plasma） | 单层 vs Airy < 1e-9；20 层均匀堆叠 vs 单层 < 1e-8；真空退化为传播相位；峰值近似高估衰减 > 10 dB | 全部满足 |
| 时变鞘套（test_time_varying_sheath） | m=0 退化为静态 < 1e-12；\|T(t)²\| ≤ 1 且确实波动；τ_c=1/f_mod | 全部满足 |
| 鞘套复合（test_sheath_microdoppler） | fp=0 真空恒等式 < 1e-9；高 fp 往返衰减 > 40 dB；闪烁频率不因标量衰减改变 | 全部满足 |

**第四层：模型与识别管道**

| 验证对象 | 判据 | 结果 |
|---|---|---|
| 微多普勒三理论量 | 叶尖瞬时频率误差 < 1%；闪烁频率/梳状间隔 = M·f_rot（误差 < 2%） | 0.0%；200 Hz 精确（2×100 Hz） |
| HRRP 模块（test_hr_profile） | 干净像 PSLR < -30 dB；穿鞘主峰衰减≈解析往返衰减（±2 dB）；三散射中心计数=3；特征 64 维归一化 | 全部满足 |
| 时变鞘套 × HRRP（test_hr_timevarying） | f_mod=5 kHz PSLR 恶化 > 20 dB；常数 fp_per_freq 退化为静态 < 1e-12；识别率下降 > 0.15 | 全部满足 |
| 多特征融合（test_fusion） | 无鞘套时融合优于任一单通道（> 0.05）；HRRP 鞘套退化 > 0.10；鞘套下微多普勒 > HRRP（> 0.10） | 全部满足 |
| 分层修正识别（test_layered_recognition） | 分层衰减比峰值近似低 > 20 dB；分层识别率高 > 0.10 | 全部满足 |
| 叶片数分类冒烟（test_recognition） | MLP / Softmax 测试集准确率 ≥ 0.80 | 满足（正式基线见 4.4） |
| 识别率曲面（test_recognition_3d） | fp=2 GHz > 0.85；fp=14 GHz < 0.75；差 > 0.2 | 满足 |
| 3D RCS 序列识别（test_drone3d_recognition） | fp=0 识别率 > 0.85；衰减后下降；同种子完全复现；MC 次数=6；三种起伏模型形状一致 | 全部满足 |
| 3D PO（test_po3d） | PO 球 vs Mie 偏差 < 5%（ka=10/20/40）；网格加密收敛；平板 σ=4πA²/λ² 误差 < 1e-6 | 全部满足 |
| 3D 网格（test_target3d） | 固定翼 32 顶点/48 面片；法向单位化且朝外；偏航 0°/90° RCS 一致 < 2% | 全部满足 |

**全链路核验**：tests/verify_claims.py 对全部关键数字、单位换算、口径
标注、文档一致性执行 61 项自动核验，全部通过（该核验与 22 个测试文件
共同构成"数字可回查"的证据链，具体数字见第 4 章与附录 B）。

### 3.2 误差来源分析

误差来源可归为四类。其一是阶梯边界表示：PEC 圆柱的误差在 0.4~0.6 dB
量级，介质圆柱（εr=4）为 1.3~3.3 dB 量级——介质体的有效半径对亚网格
平均方式敏感，本实现采用 8×8 子采样面积平均改善该误差。其二是数值
色散：Courant 因子取 0.99 已把时间离散色散压到网格色散以下，PEC 在
2–4 GHz 频段误差随频率的变化（0.41→0.58→0.54 dB）即主要来自该效应。
其三是 NFFF 轮廓采样与 DFT 截断：空场 Huygens 抵消电平（-21.2 dB）即
该误差通道的本底，远低于所研究的物理效应（三区规律幅度 > 10 dB）。
其四是等离子体高 fp 工况的倏逝场分辨率：衰减介质内场按趋肤深度指数
衰减，网格必须满足 ≥2~3 网格/趋肤深度，否则出现数值失稳（曾观测到
900 dB 级异常，调整分辨率后消除）。

网格分辨率研究（fig37）显示：PEC 圆柱在 20 cell/λ 后误差进入
0.4~0.9 dB 的平台区且非单调，说明该量级误差主要由边界表示与离散色散
共同决定，而非网格密度不足；等离子体圆柱在 30 cell/λ 下误差 < 1 dB
（0.48~0.96 dB）。据此全文采用 20 cell/λ（PEC/介质）与 30 cell/λ
（等离子体）作为默认分辨率，并在附录 B 记录复现参数。

## 4 结果与讨论

本章按"鞘套规律 → 目标与回波 → 识别基线 → 组合创新 → 特征域对照 →
3D 扩展"的顺序组织。每节先陈述该节要验证的承诺，再给出证据（图、
数据缓存），最后说明结论强度与边界。全部数字可回溯到 data/ 缓存或
tests/（3.1 节验证表），未经验证的数字不写入。

### 4.1 等离子体鞘套参数扫描：三区非单调定量图（fig14-17，data/sweep_plasma_results.*）

本节验证承诺：鞘套对目标单站 RCS 的影响不是单调衰减，而是随等离子体
频率 fp 与碰撞频率 ν 呈现"透明—截止吸收—反射主导"三区结构，且该结构
可用 2D 全场 FDTD 定量复现。仿真构型为 5 cm PEC 核外覆 10 cm 共形
等离子体壳（45 cells/λ，入射 6 GHz，ν 覆盖 0.2~8 GHz、fp 覆盖
2~16 GHz），所有 RCS 为 2D 单位长度量。

裸 PEC 核单站 RCS 为 -9.92 dB·m。三区行为如下：（1）透明区（fp<f）：
壳层近似透明，RCS 接近裸核（fp=2 GHz 时为 -10.8~-12.5 dB·m，随 ν
略有起伏）；（2）截止吸收区（fp≲f 且 ν 足够大）：电磁波进入截止
等离子体后强烈吸收，RCS 出现深凹陷，最深 -28.7 dB·m（fp=4 GHz、
ν=8 GHz），相对裸核抑制约 18.8 dB；（3）反射主导区（fp>f）：低碰撞
频率（ν≲1 GHz）下等离子体近似镜面反射，RCS 反而高于裸核，出现
-3~-5 dB·m 的平台（fp=6~16 GHz、ν=0.2 GHz 时为 -4.6~-3.4 dB·m，
相对裸核增强约 5~6.5 dB）；ν 增大后吸收压过反射，平台降至
-8~-12 dB·m。

参数映射表明两个非单调来源：固定 ν 时 RCS 随 fp 先降后升（如
ν=0.2 GHz 时 fp=2→4→6→8 GHz 对应 -10.8→-9.1→-4.6→-3.4 dB·m），
固定 fp 时 RCS 随 ν 近似单调下降（如 fp=4 GHz 时 ν=0.2→8 GHz 对应
-9.1→-28.7 dB·m，降幅约 19.5 dB）。三区结构在董畅、董文双等文献中
已有定性表述，本文的贡献是以 2D 全场 FDTD 给出定量验证与参数映射。

### 4.2 文献真实工况对照（fig18，data/real_case_71km.json）

本节验证承诺：仿真框架能复现文献真实工况的物理量级，且能分离"几何
尺度"与"等离子体"两类效应。取董畅论文的 71 km 工况参数（fp=9.5 GHz、
ν=2.4 GHz）作为输入，对 5 cm PEC 核外覆共形等离子体壳做 FDTD 计算
（入射 6 GHz）：目标单站 RCS 为 -6.04 dB·m；5 cm 裸 PEC 核为
-9.92 dB·m，同外径（10 cm）实心 PEC 圆柱为 -5.66 dB·m。

基准分离后，"相对裸核增强 3.88 dB"由两部分组成：同外径几何增强
+4.26 dB，等离子体净效应 -0.38 dB。即该工况下鞘套对目标 RCS 的净影响
很小，增强主要来自外径变大——这一分解必须在结论中分开表述，避免把
几何效应误读为等离子体效应。需要说明的是，该对照的性质是"文献参数
输入 → 自研仿真"的保真性对照，不是对董畅 RCS 结果的复现验证；71 km
的 18.2 dB 通信往返衰减（见 4.5）属于透射路径效应，与本节 RCS 结果
相互独立（频率不同）。

61 km 工况（fp=2.6 THz）按高 fp 反射主导平台做物理外推（未仿真），
fp=2.6 THz 数值来源于董畅论文中类 HTV-2 驻点线流场数据（见
docs/论文要点与工程借鉴.md"关键数据"表），答辩可溯源。

### 4.3 无人机 RCS 与微多普勒（fig10-13, fig19-21）

本节建立目标与回波基线。二维 X 形四旋翼（DroneModel，2.4 节）在
6 GHz 下的单站背向 RCS 实测为 1.39 dB·m（偏航 0°，2D 单位长度），
偏航 0° 与 90° 的单站 RCS 差为 0.0 dB（四重对称自洽，fig12-13）；
镜像对称性检验均值误差 < 2 dB（test_drone）。

微多普勒基线（35 GHz、采样率 200 kHz）：单旋翼（2 叶、叶长 6 cm、
转速 100 Hz、β=90°）最大微多普勒理论值 2515 Hz，叶尖点散射子实测
瞬时频率 2515 Hz（误差 0.0%）；包络闪烁频率与频谱梳状间隔均精确为
200 Hz = M·f_rot（fig19-21）。四旋翼时频图的多普勒范围与理论值同
量级（25% 容差冒烟判据），转速差异（90~105 Hz）在时频图上可分辨。

### 4.4 AI 识别（fig22-25，data/recognition_dataset.npz）

本节验证承诺：7 维可解释特征 + 纯 NumPy 浅层网络足以完成叶片数分类，
且结果可逐位复现。数据集为每类 500 样本（2/3/4 叶，共 1500 样本，
80/20 分层划分），单次运行（seed=0）：Softmax 回归测试准确率 90.0%，
两层 MLP 91.3%（fig22-24）。Monte-Carlo（8 次独立种子，每类 250
样本）：Softmax 89.2±1.8%、MLP 92.7±1.9%（95% CI 91.3~94.0，
正态近似，见 2.8）。

固定 SNR 独立评估（每点 1200 样本，混合 SNR 与固定 SNR 数据集配置
不同，不作直接数值比较）：SNR=5 dB 时 MLP 仍达 94.6%（fig25）。
特征层面的物理歧义——高速 2 叶片与低速 4 叶片具有相同闪烁频率
（M·f_rot 歧义）——由 MLP 借助多普勒带宽与包络峰度特征部分缓解
（fig23）。

### 4.5 创新方向 A：鞘套 × 旋翼微多普勒（fig26-27, fig39-40）

本节验证承诺：复合回波模型成立，且"透过鞘套识别"的退化可定量刻画。
窄带平板近似下复合回波为 s_plasma(t)=T(f0)²·s_rotor(t)（2.7 节），
其中 T 为 Drude 平板单程透射复系数。物理一致性：fp=0 退化为真空；
往返衰减随 fp 单调增大；标量衰减不改变闪烁频率（fp=12 GHz 工况下
仍为 200 Hz，test_sheath_microdoppler）。

"透过鞘套识别"（叶片数分类，固定噪声 SNR=10 dB，均匀峰值平板口径=
保守上限）：71 km 工况（fp=9.5 GHz，往返衰减 18.2 dB）单次运行识别率
92.0%，Monte-Carlo（6 次）95.9±1.1%；fp=12 GHz（41.5 dB）单次
48.7%，MC 51.3±3.4%（fig27、fig36）。即衰减 18 dB 量级时识别率仍
保持高位，衰减超过 40 dB 后才跌至随机附近。

双口径修正（见 4.14-4.15）：分层/RMS 为真实口径，fig39 的 MC 显示
fp=12 GHz 时分层模型识别率 99.3±0.7%、RMS 模型 99.0±0.6%——"高 fp
失效"是均匀峰值近似下的保守下限，不是普遍结论。机制归因（fig40，
SNR 匹配对照，MC n=6）见 4.16：识别退化由有效信噪比挤压决定，标量
色散不额外破坏特征。

查新口径（查新记录 #8/#9）：已读 36 篇 CNKI + 国际库检索（网页定向
+ CrossRef/arXiv API）范围内未见该组合场景；相邻工作已披露并差异
定位（Qian-Xia 2015 旋转高超微多普勒提取、Petervari 2026 尾迹
等离子体 RCS/微多普勒实验、Bian 2020 DRCS 分类、Tang 2020 桨叶数
奇偶识别、Sheleg 2026 叶片编码识别、时变鞘套 ISAR/脉冲内回波线）。

### 4.6 创新方向 C：时变鞘套 × 微多普勒（fig28-29）

本节验证承诺：乘性时变调制不破坏包络闪烁特征，识别率对波动频率稳健。
时变模型 fp(t)=fp0·(1+m·sin2πf_mod·t)（m=0.5，fp0=9.5 GHz），信道
相干时间 τ_c≈1/f_mod（参照李小平等 2025 的实验结论）。扫描波动频率
20 Hz~5 kHz（τ_c=50 ms~0.2 ms），识别率全程 92.0%~99.3%（单次运行，
MC 未重跑该组）：f_mod=0 静态为 92.0%，20/50 Hz 上升至 98.7%/99.3%，
200/500 Hz 回落至 95.3%/93.3%，1 kHz 为 92.0%，2/5 kHz 又升至
98.7%/99.3%（data/time_varying_results.json）。

机制解释：闪烁频率特征提取自包络 FFT 峰位，乘性时变调制不改变峰位；
识别退化的主因是静态衰减挤压信噪比（4.5），而非时变调制本身。该结论
与 4.9 的 HRRP 行为（相位相干特征被时变破坏）形成对照，是"包络特征
稳健性"的旁证。

### 4.7 距离像域：HRRP 色散效应与识别退化（fig30-31）

本节验证承诺：HRRP 是相位相干特征，对鞘套色散敏感，与微多普勒的包络
稳健性形成互补。单散射中心距离像（10 GHz、带宽 2 GHz、Hann 窗）：
干净像主峰 -7.1 dB、PSLR -40.5 dB；静态鞘套（fp=9.5 GHz）主峰
-24.1 dB（衰减 17.0 dB，与解析往返衰减一致，±2 dB 判据）、PSLR
-39.2 dB——静态鞘套以衰减与展宽为主，显著假目标需时变鞘套（见 4.9）。

识别退化（SNR=30 dB，单次）：散射中心数分类的经典峰值计数基线
97.0%（fp=0/8 GHz）→ 51.0%（fp=9.5 GHz）→ 18.7%（fp=12/14 GHz）；
原始 HRRP+MLP 87.5% → 45.0% → 32.5%（fp=12）→ 30.8%（fp=14）
（fig31）。对比结论：HRRP（相位相干）在 9.5 GHz 即严重退化，而微多
普勒（包络）在同等衰减下仍保持高位（4.5）——这是多特征融合的动机
（4.11）。

### 4.8 识别率三维曲面：fp × ν × SNR（fig32）

本节验证承诺：识别退化与鞘套衰减等值线重合，指向有效信噪比机制。
105 工况（fp 7 × ν 5 × SNR 3；每格 450 样本、80/20 划分训练 360/
测试 90，单次 seed=0；失效定义为识别率 <0.5），数据
data/recognition_surface.npz 与 meta JSON。

分档结果：fp≤6 GHz 识别率 98%~100%；fp=8 GHz 97%~99%，仅低 SNR/
高 ν 一格为 85.6%；fp=9.5 GHz 出现明显 SNR 依赖（48.9%~98.9%）；
fp≥12 GHz 跌至随机附近（fp=12 为 46.7%~61.1%，fp=14 为
45.6%~55.6%）。按 acc<0.5 定义，fp≥12 GHz 共 9/30 格失效（30%，
集中于 SNR=10 dB 与高 ν 工况），并非"全失效"。

失效格对应的往返衰减为 37.6~61.1 dB；按 SNR 分组，失效格平均衰减为
50.8 dB（SNR=5，n=2）、47.4 dB（SNR=10，n=5）、56.1 dB（SNR=20，
n=2），样本量小、不构成单调趋势结论。定性的机制结论是：失效边界随
有效 SNR 平移，与衰减等值线（10/20/30/40 dB）重合——曲面悬崖与
鞘套衰减等值线对应，支持"退化=有效信噪比挤压"（强证据见 4.16 匹配
对照）。

### 4.9 时变鞘套 × HRRP：已读范围内首验（fig33）

本节验证承诺：时变鞘套破坏距离像相位相干性，产生假目标并使识别
退化，与微多普勒形成对照。逐频点建模：频率扫描期间 fp(t) 波动，
每个频点看到不同透射系数，距离像相位相干性被破坏。f_mod=5 kHz 时
PSLR 从 -39.2 dB 恶化到 -0.9 dB（假目标增强 38.3 dB），在模型中
再现赵东生等描述的时变假目标现象（data/hr_timevarying_results.json）。

特征对比（方向性，非匹配）：HRRP 峰值计数识别率 53.3% → 13.3%
（f_mod=0 → 5 kHz，单次，SNR=30 dB），而微多普勒 MLP 全程
93.1%~100%（SNR=10 dB）——HRRP 被时变破坏、微多普勒稳健。该对比的
任务与 SNR 不同，属方向性对比；匹配的四分类对照见 4.11（fig35）。
指标说明：fig33(b) 的"目标邻域峰值变化"在目标 10 m±0.5 m 窗口内
计算，f_mod≥1 kHz 时为负——时变鞘套在目标邻域产生强于静态主瓣的
假目标（再聚焦），属真实物理而非指标错误。

### 4.10 全波验证：FDTD 共形壳包覆无人机（fig34）

本节验证承诺：平板 T² 近似的适用边界由全波确定。FDTD 支持任意几何
PEC 核 + 共形等离子体壳（dilate_mask 膨胀构造，2.4 节），碰撞频率
统一按 rad/s（2π·2 GHz）传入，与解析参考同物理条件。结果（2D 单位
长度，@6 GHz，data/drone_plasma_shell.json）：裸机 4.29 dB·m，
fp=4/6/8/9.5/12 GHz 时壳层目标为 1.30 / -0.05 / 3.75 / 4.59 /
5.03 dB·m，不透明 PEC 外边界为 10.86 dB·m。

关键发现：共形壳的 RCS 不随 fp 崩塌（fp=12 GHz 仍为 5.03 dB·m，
介于裸机与不透明壳之间），而平板 T² 近似在高 fp 预测崩塌——说明
"平板在前"窄带近似对共形包覆壳不适用（模型边界诚实披露，见 2.7）。
fp=0 时壳层退化为真空，RCS 与裸机一致（4.29 dB·m，退化极限测试
通过）。

### 4.11 多特征融合：互补性成立，拼接融合会被损坏通道拖累（fig35）

本节验证承诺：微多普勒与 HRRP 特征互补（干净时融合优于单通道），但
鞘套下拼接融合被损坏通道拖累。四分类任务（叶片数 × 散射中心数）、
SNR=20 dB。单次：无鞘套时微多普勒 54.2%、HRRP 40.3%、拼接融合
78.5%；71 km 鞘套下微多普勒 54.2%（稳健）、HRRP 25.0%、融合 42.4%
（data/fusion_results.json）。

MC（6 次，每类 120 样本）：无鞘套融合 76.7±3.3%，配对差
"融合-微多普勒" +27.3±6.6 pp（互补收益显著）；鞘套下融合
48.6±5.4% ≈ 微多普勒 48.4±3.4%，配对差 +0.2±6.0 pp（区间覆盖 0，
"收益被抹平"；见 2.8 配对口径）。结论：特征互补性成立，但拼接融合
的增益被损坏通道拖累，需可靠性加权或决策级融合。注意四分类单通道
存在约 50% 的信息上限，微多普勒"稳健"指鞘套前后无显著变化
（48.4~49.5%），不应读成"高性能"。

### 4.12 Monte-Carlo 统计（fig36，data/recognition_stats.json）

本节汇总全部 MC 结果并统一统计口径（2.8 节）。叶片数分类（8 次，
每类 250 样本）：Softmax 89.2±1.8%、MLP 92.7±1.9%（95% CI
91.3~94.0）。透过鞘套（6 次，均匀峰值平板口径=保守上限）：fp=0/8/
9.5/12 GHz 对应 99.2±0.7% / 99.2±0.8% / 95.9±1.1% / 51.3±3.4%。
融合（6 次，每类 120 样本）：无鞘套 76.7±3.3%；鞘套下 48.6±5.4% ≈
微多普勒 48.4±3.4%，配对差 +0.2±6.0（n=6，区间覆盖 0）。

全部链路固定种子、可逐位复现；95% CI 为正态近似（n=6~8，未做正态性
检验，recognition_stats.json 的 ci_method 字段）；若改用 t 分布，
叶片 MLP 在 n=8 时 t(7)=2.365 对应的 CI 约 91.1~94.3，比正态近似
每侧宽约 0.3 pp。

### 4.13 网格分辨率研究（fig37）

本节验证承诺：默认分辨率的误差进入平台区，结果不依赖网格密度。
PEC/等离子体圆柱 RCS 误差随 cells/λ 变化（3 频点平均，边距按波长
缩放）：PEC 在 20 cell/λ 后误差进入 0.4~0.9 dB 平台且非单调，说明
该量级误差由阶梯边界与离散色散共同决定而非网格不足；等离子体圆柱在
30 cell/λ 下误差 0.48~0.96 dB（3.1 节）。据此全文采用 20/30 cell/λ
默认分辨率。

### 4.14 分层鞘套模型（fig38，data/layered_sensitivity.json）

本节验证承诺：均匀峰值近似显著高估衰减，RMS≈分层在假设剖面族内成立。
采用 ABCD 转移矩阵 TMM（单层与 Airy 解析解一致 <1e-8），剖面参照
张海峰（2022）NASA RAMC 数据形态：电子密度近壁面最高、向外指数衰减
（指数 3.5，20 层）。对比（10 GHz）：均匀峰值 18.2 dB、分层 4.4 dB、
均匀 RMS 3.0 dB；6 GHz：均匀峰值 42.8 dB、分层 11.3 dB、均匀 RMS
11.1 dB——峰值近似高估衰减约 3~4 倍。

剖面族敏感性（指数 2~5 × 层数 10~40，9 个组合，data/
layered_sensitivity.json）：6 GHz 分层衰减 9.0~16.1 dB、10 GHz
3.6~5.9 dB——"RMS≈分层"在该假设剖面族内成立（10 GHz 处 RMS 与分层
差 <1.5 dB），但不宣称普适。均匀峰值近似的高估由 test_layered_plasma
以 >10 dB 判据锁定。

### 4.15 分层修正实验：识别率曲线右移（fig39，MC）

本节验证承诺：真实口径下"高 fp 失效"显著缓解。三种模型重跑"透过
鞘套识别率 vs fp"（SNR=10 dB，6 次重复，data/layered_recognition_
stats.json）：

| fp 峰值 | 均匀峰值 | 均匀 RMS | 分层 TMM |
|---|---|---|---|
| 9.5 GHz | 18.2 dB / 95.9±1.1% | 3.0 dB / 99.2±0.5% | 4.4 dB / 99.0±0.6% |
| 12 GHz | 41.5 dB / 51.3±3.4% | 5.5 dB / 99.0±0.6% | 9.1 dB / 99.3±0.7% |
| 14 GHz | 61.0 dB / 55.8±2.9% | 9.5 dB / 99.3±0.7% | 14.6 dB / 98.1±1.0% |

结论：方向 A 的"高 fp 失效"是均匀峰值近似的保守下限；真实分层剖面下
识别鲁棒性显著更高（fp=12 GHz 由 51.3% 提升至 99% 量级）。

### 4.16 SNR 匹配对照（fig40，MC n=6，data/snr_matched_control.json）

本节验证承诺：识别退化由有效信噪比决定，标量色散不额外破坏特征。
设计：(a) 鞘套条件——鞘套衰减 + 固定噪声（标称 SNR=10 dB）；
(b) 匹配条件——无鞘套 + 噪声调到相同有效 SNR。MC 结果（n=6，
mean±SD，与 fig36 同协议）：

| fp | 鞘套条件 | 匹配条件 | 配对差（mean±SD） | 配对差 95% CI |
|---|---|---|---|---|
| 0 GHz | 99.2±0.7% | 99.1±0.7% | +0.1±0.2 pp | [-0.1, 0.3] |
| 4 GHz | 99.1±0.7% | 99.2±0.7% | -0.1±0.2 pp | [-0.3, 0.1] |
| 8 GHz | 99.2±0.8% | 99.2±0.8% | ≈0 | ≈0 |
| 9.5 GHz | 95.8±0.9% | 95.3±0.9% | +0.4±1.5 pp | [-0.7, 1.6] |
| 12 GHz | 52.3±3.3% | 51.7±3.3% | +0.7±3.2 pp | [-1.9, 3.2] |
| 14 GHz | 54.3±5.2% | 51.2±5.2% | +3.1±2.4 pp | [1.2, 5.0] |

逐运行平均绝对差 0.012±0.004（单次 0.007~0.018）；判定标准为配对差
是否落在 ±1 SD 内。fp≤12 GHz 各点 CI 覆盖 0，曲线重合成立；fp=14 GHz
（衰减 61 dB、有效 SNR -51 dB，两条件均已跌至随机附近）配对差 CI
不覆盖 0，方向为鞘套侧不劣于匹配侧——未出现"色散额外破坏特征"的
证据。结论：识别退化由有效信噪比决定，方向 A 的机制归因从相关性
升级为对照支持；"曲线重合"按上述逐点偏差披露，不作绝对断言。

### 4.17 3D 高频散射可行性原型（fig41，data/po3d_sphere_results.json）

本节验证承诺：3D 高频（PO）路线成立，可作为 2D 全波之外的快速散射
通道。背景：无人机在 10~35 GHz 为电大目标，3D 全波 FDTD 网格爆炸，
工程上以高频近似（物理光学 PO）为标准做法；微多普勒模型本身已是
3D 运动学，缺口在 3D 散射截面。原型闭环：

1. src/mie3d.py：PEC 球 Mie 精确解，光学定理 C_ext=C_sca 相对差
   <1e-9（ka=1/3/10/30，实测最大 1.4×10⁻¹⁶）；
2. src/po3d.py：UV 球三角网格 + 照亮区 PO 面片积分，与连续 PO
   积分一致（<0.1%）；
3. 背向 RCS 对比（a=1 m）：ka=5/10/20/40 时 PO 相对 Mie 误差
   -2.0% / -1.8% / -0.1% / +1.4%，并随 ka 收敛到高频极限 πa²。

网格规则：λ/8 级面片（n_theta≈4ka）在球网格（160×240）上验证，
可达 1~3% 精度。该规则针对平滑解析曲面；无人机图元网格（四旋翼
492 面片、固定翼 48 面片）不满足 λ/8 级几何离散，其面片相位由面内
32×32 子分积分补偿，几何保真度依赖图元构型（边界见 4.18）。

### 4.18 3D 无人机网格与 PO RCS（fig42-43，data/drone3d_rcs.json）

本节验证承诺：3D 无人机网格的 RCS 量级符合文献范围，且伪影被显式
披露。src/target3d.py 以解析图元组装 3D 四旋翼三角网格（机身盒 +
4 条 45° 机臂 + 4 电机 + 4 旋翼盘，272 顶点 / 492 面片，法向显式
朝外并校验，支持偏航/俯仰/横滚）。

PO 面片相位精度：大面片（≈5.6λ）用面内 32×32 子分积分（≈λ/5.7），
避免质心相位高估镜面回波；平板正入射解析锚点 σ=4πA²/λ²（误差
<1e-6）。背向 RCS（10 GHz，水平入射、垂直极化）：随偏航
-44.2~-10.7 dBsm，随俯仰 -27.5~-10.7 dBsm，量级符合小型四旋翼
X 波段范围，与黄勇等动态测量统计、王瑶瑶 MoM 计算、田鹤等 X 波段
实测序列识别一致。简化披露：旋翼用实心盘近似（正入射会高估镜面），
PO 为一阶近似，不含多次散射与边缘绕射。

固定翼网格披露：固定翼为 4 个盒体图元（32 顶点/48 面片），主翼是
1 m×0.12 m 轴对齐平板，10 GHz 正入射平板镜面理论 RCS ≈ +23 dBsm，
与缓存 wing 序列峰值 20.36 dBsm 吻合——该镜面闪光为网格构型伪影，
不是固定翼目标物理特性；"量级符合文献"的结论仅对四旋翼类成立，
fig44/45 中 wing 类的可区分性含该伪影成分。

### 4.19 3D 等离子体因子与 RCS 序列识别（fig44-45，data/drone3d_recognition.json）

本节验证承诺：3D 侧的退化模式与 2D 方向 A 机制一致（一致性推断）。
等离子体 3D 化采用均匀层往返因子 |T(f)|⁴（po3d.plasma_roundtrip_
factor，与 2D 方向 A 同口径，窄带、平板在前近似）。口径说明：|T|⁴
为均匀层保守上限，fig34 已证明平板 T² 对共形包覆壳不适用、高 fp 不
崩塌，故 3D 退化曲线为保守口径下的原型结果，真实共形壳 3D 识别需
全波/分层扩展（列入展望）。识别输入为三类目标（四旋翼/固定翼/球）
的 RCS-偏航序列（10 GHz，36 点，36 维特征），叠加固定噪声地板
（-40 dBsm）后训练 MLP：

| fp (GHz) | 衰减 | 识别率（6 次重复 mean±std） |
|---|---|---|
| 0 | 0 dB | 100.0±0.0% |
| 8 | 9.0 dB | 100.0±0.0% |
| 9.5 | 18.2 dB | 99.4±0.6% |
| 12 | 41.5 dB | 63.9±2.4% |
| 14 | 61.0 dB | 37.6±4.6% |

退化模式与 2D 方向 A 一致（fp=9.5 仍高位、fp≥12 下降）；fig40 匹配
对照是该机制的强证据，本 3D 实验为一致性推断、非匹配对照（R-M3）。
均匀标量衰减本身不改变序列形状，只有叠加固定噪声地板后才产生退化。
简化披露：PO 一阶、旋翼实心盘、均匀层平板近似；95% CI 按正态近似
（n=6，见 cache 的 ci_method）。

噪声模型稳健性（fig45，data/drone3d_fluctuation.json）：固定地板 /
χ²（Swerling I）/ 对数正态（σ=0.5）三种协议下退化趋势一致
（fp=0/8/9.5/12/14 GHz：fixed 100/100/99.4±0.6/63.9±2.4/
37.6±4.6%；χ² 100/100/99.6±0.4/66.5±2.9/44.9±4.3%；对数正态
100/100/100.0±0.0/64.3±4.2/47.6±2.3%），结论对噪声模型稳健。
χ²/对数正态建模参照黄勇等（2011）对无人机动态 RCS 的统计研究；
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
