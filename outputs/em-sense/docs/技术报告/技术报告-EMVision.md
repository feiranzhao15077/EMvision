# EMVision（电磁慧眼）技术报告（草稿）

> 阶段 4：第 1-5 章正文与摘要已填充（2026-08-15，数字经实测复核；
> 22 测试文件 61 项测试 + 62 项证据链核验全绿），附录 C 文献表待补全。
> 2026-08-12 审稿修复轮已并入：识别链路固定种子、fig33 可复现、
> fig34 碰撞频率单位统一（2π·2 GHz）、新增 SNR 匹配对照（fig40）、
> 分层剖面敏感性（fig38 阴影带）、fig39 改为 MC、71 km 基准分离
> 几何/等离子体、2D RCS 单位显式声明、双口径（均匀峰值保守上限 /
> 分层与 RMS 真实口径）与查新表述收窄。所有关键数字有数据缓存。

## 摘要

面向低慢小无人机威胁与高超声速飞行器等离子体鞘套（"黑障"）两类雷达
探测识别挑战，本文注意到两条研究线——等离子体鞘套电磁特性与旋翼微多
普勒目标识别——各自成熟但尚未相交，并在已读 36 篇 CNKI 文献与国际库
检索（网页定向 + CrossRef/arXiv API，查新记录 #8/#9）范围内未见
"等离子体鞘套 × 旋翼无人机微动特征目标识别"的组合框架与定量结论。为此
本文从零实现了全链路自研工具链：二维 TMz 时域有限差分（FDTD）求解器
（CPML、TF/SF、近远场变换）经 PEC/介质/等离子体圆柱 Mie 级数解析解
严格验证（RCS 中位误差 0.4~1.0 dB），结合 Drude 等离子体 ADE、无人机
几何建模、刘鲁涛叶片积分微多普勒模型与纯 NumPy 浅层网络识别（不依赖
scikit-learn/torch），共 22 个测试文件、61 项测试与 62 项证据链核验
全绿。结果表明：鞘套
对目标 RCS 呈"透明—截止吸收—反射主导"三区非单调影响，71 km 真实工况
（fp=9.5 GHz）下识别率在 18.2 dB 往返衰减时仍达 95.9±1.1%（MC），
衰减超过 40 dB 后才跌至随机附近（51.3±3.4%）；SNR 匹配对照（MC n=6，
平均绝对差 0.012±0.004）证明识别退化由有效信噪比挤压决定，标量色散
不额外破坏微动特征；在分层/RMS 真实口径下，fp=12 GHz 识别率提升至
99% 量级，远高于均匀峰值保守估计。上述结论为仿真自洽、尚无实测外验，
但为"透过等离子体介质的目标识别"提供了可复现的定量基准，并与国际
实验线（尾迹等离子体 RCS/微多普勒测量）形成互补。

关键词：FDTD；等离子体鞘套；RCS；微多普勒；目标识别；2D TMz

## 1 绪论

### 1.1 研究背景与意义

低慢小无人机（旋翼类）在军事与民用场景的快速普及，使雷达对微小、慢速、
低空目标的探测与识别成为持续热点。旋翼旋转产生的微多普勒效应是识别
无人机类型、叶片数与转速的核心信息源：叶片回波的时域闪烁、频域梳状谱
与理论量（最大微多普勒、闪烁频率 M·f）之间具有可解析的对应关系，为
"物理可解释特征 + 数据驱动识别"提供了天然接口。

与此同时，高超声速飞行器再入大气层时，表面气体被剧烈压缩与电离，形成
包覆飞行器的等离子体鞘套。鞘套中的自由电子使电磁波强烈衰减、相移并
产生时变调制，造成通信"黑障"与雷达探测困难，是制约临近空间飞行器
发展的经典难题。现有研究主要从通信信道（透射系数、相干时间、编码）
与检测域（RCS、一维距离像、ISAR 成像）两条路线展开，而鞘套对
"旋翼类微动目标识别"的影响——尤其是透过鞘套的识别退化程度与机制——
长期未被系统研究。

本文认为该交叉点是既有研究的自然延伸：一方面，旋翼微多普勒特征是包络
型特征，理论上对幅度衰减稳健；另一方面，鞘套的色散与时变调制可能破坏
相位相干型特征（如 HRRP）。把两条成熟的研究线组合起来，可以回答一个
此前无定量答案的问题：透过等离子体鞘套，旋翼无人机的微多普勒识别会
退化到什么程度、为什么退化。这一答案对"黑障"环境下的目标识别、等离子
体包覆目标的探测评估均具有直接意义。

技术路线上，时域有限差分（FDTD）方法天然适合宽带、色散、非均匀介质
的电磁仿真，配合解析基准（Mie 级数）可实现严格验证；而雷达目标实测
数据稀缺且难以覆盖鞘套工况，仿真数据驱动的智能识别成为可行且可复现的
研究范式。本文据此构建"物理建模 → 数值验证 → 规律定量化 → 目标与回波
→ 智能识别 → 机制验证"的全链路自研工具链，作为复试与后续研究的能力
证据。

### 1.2 文献综述

本节综述 36 篇 CNKI 定向检索文献（等离子体/方法线 18 篇 + 微多普勒/
识别/RCS 线 18 篇，要点见 docs/论文要点与工程借鉴.md 与 docs/论文要点
与工程借鉴-微多普勒与识别.md），并披露国际相邻工作。

**① 等离子体鞘套电磁特性（5 篇）。** 曹伯威对 RAMC-Ⅱ 钝头体建立了
热化学非平衡流场与 SAR 回波模型，给出 fp≈8.98√Ne 与碰撞频率经验公式，
并研究了恒定/周期磁场对电子密度的调控——其"一维取线回波模型"的局限
恰可由二维全场 FDTD 补足。董畅把流场映射为电磁参数并给出等离子体的
六类划分框架，其类 HTV-2 在 71 km 的驻点线参数（fp≈9.5 GHz、
ν≈2.4 GHz）是本文真实工况对照的输入来源。王召迎用 ADE-FDTD 研究鞘套
透射/相移并用 BP 网络由衰减反演平均电子密度（误差 <6%）——是"物理量
→ 机器学习"的直接先例。毛鸿昌建立二维轴对称 MHD + Maxwell 耦合模型，
指出周期+静磁场组合可使 L 波段穿透、二维平面模型会高估鞘套厚度 3 倍。
欧阳文冲以大气压等离子体射流与激波管实验验证太赫兹传输——是五篇中
唯一带实验验证的工作，也是"仿真参数有实验依据"的引用锚点。

**② 旋翼微多普勒（4 篇）。** 刘鲁涛给出叶片积分时域回波模型
s_nm(t)=L·sinc[2πL·p(t)/λ]·exp(-j4π[R_n+0.5L·p(t)]/λ) 及倒谱/梳状谱
参数估计方法（35 GHz 实测），本文的微多普勒模块即按此模型实现并做
三量验证。何佳婕用 LFMCW 回波 + 时频分析，以逆 Radon 变换区分悬停
无人机与鸟类。姚璐提取主多普勒+微多普勒调制特征，用决策树 + RBF-SVM
完成窄带雷达目标识别。张建隆综述激光微多普勒体制的探测识别进展。

**③ HRRP 与稀疏重建（2 篇）。** 陈婷研究结合方位角辅助信息的高分辨
距离像（HRRP）识别，系统处理 HRRP 的方位/强度/平移敏感性；董行用稀疏
贝叶斯学习实现高速目标 HRRP 重建与微动参数估计。二者确立了 HRRP 作为
相位相干特征域的研究基线，也是本文 4.7/4.9 节对照的参照。

**④ 深度学习识别（4 篇）。** 周玉军综述了 CNN/RNN/Transformer 三类
雷达无人机识别架构；李洋研究类增量学习中的灾难性遗忘问题；张永权把
RCS 序列特征与运动学特征融合进 DLSTM 跟踪（OSPA 距离降低 10% 以上）；
罗娇在地杂波背景下用时频特征 + SVM 联合检测悬停无人机。本文识别线
采用"可解释特征 + 纯 NumPy 浅层网络"建立基线，避免对重型深度学习框架
的依赖，便于逐位复现与复试展示。

**⑤ RCS 测量/计算/序列识别（5 篇）。** 王瑶瑶以 MoM+RWG 面片计算小型
无人机 RCS；黄勇对无人机动态 RCS 实测做 χ²/对数正态统计建模；田鹤用
RCS 序列统计特征（LFSC/MFCC）+ GMM/HMM 实现编队无人机群运动状态识别
（X 波段实测 >94%）；赵腾飞以无人机系挂龙伯球做 RCS 标定；丁晓东把
动态 RCS 用于航迹规划。田鹤等的工作与本文 3D RCS 序列识别直接对照——
差异在本文叠加了鞘套衰减因子且为仿真自洽链路。

**⑥ 等离子体包覆散射与 PO 边界（4 篇）。** 张宝贤用 FDTD 计算等离子体
包覆导体圆柱/球/锥球的散射（含时变包覆的频谱调制）；张艳艳用高频物理
光学（PO）建模鞘套包覆目标回波并分析 HRRP/二维成像退化；李岳锋用迭代
物理光学（IPO）+ 等效边缘电流（EEC）处理腔体多次散射与边缘绕射；张琼杰
建立动态鞘套信道空时域模型并用空时短帧喷泉码自适应编码。这四篇共同
确立了两条边界：FDTD 全波适合精确小目标，PO 高频近似适合电大目标，
二者互补——本文的 2D 全波 + 3D PO 双保真链路即由此而来。

**⑦ 国际相邻工作披露（查新记录 #8/#9）。** 在国际库检索（IEEE Xplore/
Elsevier/MDPI/arXiv 网页定向 + CrossRef/arXiv API 正式检索）范围内，
与本项目最近的相邻工作包括：Qian 与 Xia（IEEE ICCEM 2015）对旋转高超
目标+鞘套散射做微多普勒参数提取；Bian 等（Remote Sensing 2020）用
DRCS 统计特征做高超目标分类；Tang 等（JSEE 2020）做旋翼桨叶数奇偶
识别与机动意图分类（无鞘套）；Sheleg 等（IEEE T-RS 2026）通过在桨叶
加装编码散射体实现无人机 VIN 式识别（需主动改装目标）；Petervari 等
（Aerospace Sci. Technol. 2026）在激波风洞实验中联合测量尾迹等离子体
的 RCS 与微多普勒（对象为高超尾迹，非无人机旋翼）；Xie 等（2022）与
Chen 等（2026）分别研究时变鞘套的 ISAR 成像与脉冲内回波建模。

**查新口径。** 已读 36 篇 CNKI + 国际库两层检索范围内，未见"等离子体
鞘套 × 旋翼（叶片）微多普勒 × 目标类型/叶片数识别"完整组合；相邻工作
已在引言逐条披露并做差异定位（旋翼叶片 vs 再入体姿态旋转、识别任务 vs
参数提取/检测、透过鞘套退化归因 vs 现象描述）。该表述限于本次检索范围，
不作绝对空白断言（最终措辞【待 Pro 定稿】）。

### 1.3 本文工作与章节安排

本文工作可概括为六层管线：物理建模（2D TMz FDTD + 解析基准）→ 数值
验证（22 测试 61 项 + 62 项核验全绿）→ 鞘套规律定量化（三区非单调 +
文献工况对照）
→ 目标与回波（无人机 2D/3D、微多普勒）→ 智能识别（可解释特征 + 纯
NumPy MLP）→ 机制验证与特征域（SNR 匹配对照、HRRP/融合、3D 扩展）。
创新点定位为三点：其一，组合场景空白——"鞘套×旋翼微动目标识别"在
检索范围内无直接先例；其二，全链路自研——从 FDTD 到识别不依赖商业
软件与现成 ML 库，数字可逐位复现；其三，机制归因——透过鞘套的识别
退化由有效信噪比挤压决定（SNR 匹配对照支持），且双口径（均匀峰值保守
上限 vs 分层/RMS 真实口径）下结论显著不同。

全链路如图 1 所示。后续章节安排：第 2 章给出方法与模型及边界；第 3 章
给出四层验证与误差来源；第 4 章给出鞘套规律、识别基线、组合场景退化
与归因、特征域对照及 3D 扩展结果；第 5 章总结结论、边界与展望。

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
测试文件、61 项测试通过；tests/verify_claims.py 的 62 项证据链核验
全部通过。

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
标注、文档一致性执行 62 项自动核验，全部通过（该核验与 22 个测试文件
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
20 Hz~5 kHz（τ_c=50 ms~0.2 ms），识别率全程 92~99%（实测
92.0%~99.3%，单次运行，MC 未重跑该组）：f_mod=0 静态为 92.0%，
20/50 Hz 上升至 98.7%/99.3%，200/500 Hz 回落至 95.3%/93.3%，
1 kHz 为 92.0%，2/5 kHz 又升至 98.7%/99.3%
（data/time_varying_results.json）。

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

### 5.1 结论

本文围绕"透过等离子体鞘套的旋翼无人机微多普勒识别会退化到什么程度、
为什么退化"这一核心问题，完成了全链路自研仿真-识别框架并给出定量答案，
结论如下：

（1）组合场景框架成立。在已读 36 篇 CNKI + 国际库两层检索范围内未见
"鞘套×旋翼微动目标识别"组合（查新记录 #8/#9）；本文以"2D TMz FDTD
精确求解 + 解析基准严格验证 + 微多普勒解析模型 + 可解释特征识别"的
全链路自研实现填补了该组合的框架与定量数据空白。全部实现基于纯
NumPy，不依赖商业电磁软件与现成机器学习库，22 个测试文件 61 项测试与
62 项证据核验
全绿，关键数字可逐位复现。

（2）识别退化由有效信噪比挤压决定。SNR 匹配对照（MC n=6，平均绝对差
0.012±0.004）表明，鞘套条件与等有效信噪比干净条件的识别率总体重合，
未出现"色散额外破坏微动特征"的证据；闪烁频率对幅度衰减与时变调制均
稳健。该机制结论具有可迁移性——凡透过色散/衰减介质的目标识别，其退化
都应按有效信噪比而非特征失真来归因。

（3）口径选择显著改变结论。均匀峰值平板近似（保守上限）下 fp=12 GHz
识别率仅 51.3±3.4%；分层/RMS 真实口径下提升至 99% 量级（99.3±0.7%/
99.0±0.6%）。任何"高 fp 导致识别失效"的表述都必须标注口径，否则会
把保守估计误读为普遍结论。同理，71 km 工况下鞘套对 RCS 的净效应
（-0.38 dB）远小于几何尺度效应（+4.26 dB），"可探测性增强/减弱"的
表述必须做几何-等离子体分离。

以上结论均为仿真自洽（无实测外验），识别率 CI 为正态近似（n=6~8），
3D 侧退化机制为一致性推断而非匹配对照——强度与边界已在各章显式标注
（R-M1~R-M4）。

### 5.2 展望

（1）实测外验：与激波风洞或实验室等离子体装置（对标欧阳文冲的 APPJ
装置与 Petervari 等 2026 的激波管实验）合作，测量透过鞘套的旋翼回波，
把"仿真自洽"升级为"仿真+实测"双重证据；该方向与等离子体物理、无线电
物理方向的导师课题高度契合。

（2）模型扩展：共形壳 × 旋翼复合回波的全波验证（当前 2D 方向 A/C 为
平板窄带近似，fig34 已证明边界）；3D 共形等离子体壳 + 全波/分层 TMM
组合；固定翼网格几何伪影修正（fig44 中 wing 类的镜面闪光为构型伪影，
需以圆角/多面体图元替代轴对齐平板）。

（3）方法扩展：识别模型由浅层网络升级为 1D-CNN/轻量 Transformer 并做
公平对比（周玉军综述框架）；结合稀疏贝叶斯重建（董行）与辅助信息学习
（陈婷）；多参数联合反演（王召迎思路的扩展）；多目标跟踪（张永权
DLSTM+RCS 思路）。

（4）工程化与发表：补齐 Scopus/IEEE Xplore 正式检索式存档；整理附录 C
GB/T 7714 文献表；形成可提交的技术报告与期刊论文（引言按查新 #9 披露
相邻工作并做三层差异定位）。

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

> 格式：GB/T 7714-2015 顺序编码制。编号为草稿顺序（中文文献按正文引用
> 与综述分组，国际文献按查新记录 #8/#9 书目），正文 [n] 标注将在最终
> 排版时逐句对应校准。带【待补充】的字段需在投稿/提交前从原文补齐
> （口径红线：缺文献卷期页码标【待补充真实文献】，不得臆造）。

### C.1 中文文献（已读 36 篇）

[1] 曹伯威. 高超声速飞行器等离子体鞘套包覆雷达回波特性研究[D]. 西安:
西安电子科技大学, 2023.

[2] 董畅. 电磁波在等离子体鞘套中的传输特性研究[D]. 西安: 西安电子科技
大学, 2023.

[3] 王召迎. 等离子体鞘套中的电磁波传播与参数反演问题研究[D]. 西安:
西安电子科技大学, 2023.

[4] 毛鸿昌. 电磁波在时变磁场调控的等离子体鞘套中传播特性研究[D].
西安: 西安电子科技大学, 2023.

[5] 欧阳文冲. 动态再入等离子体鞘套及太赫兹波传输特性理论与实验研究
[D]. 合肥: 中国科学技术大学, 2023.

[6] 刘鲁涛, 谢良正, 莫禹涵. 旋翼无人机雷达回波特征分析与参数估计方法
[J]. 国防科技大学学报, 2025, 47(2): 202-211.

[7] 何佳婕. 基于微多普勒效应的多旋翼无人机检测与跟踪技术研究[D].
哈尔滨: 哈尔滨工业大学. 【待补充：年份】

[8] 姚璐, 柴晓飞, 任哲毅, 等. 基于多普勒调制的无人机目标识别[J].
火控雷达技术. 【待补充：年份/卷期/页码】

[9] 张建隆, 等. 基于激光微多普勒的旋翼无人机探测和识别技术进展[J].
【待补充：刊名/年份/卷期/页码】

[10] 陈婷. 结合辅助信息的高分辨距离像目标识别方法研究[D]. 西安:
西安电子科技大学. 【待补充：年份】

[11] 董行. 基于稀疏信号恢复的高速目标高分辨距离像重建与微动参数估计
方法研究[D]. 【待补充：单位/年份】

[12] 周玉军, 欧阳可赛, 程强. 面向雷达无人机目标检测识别的深度学习方法
综述[J]. 现代雷达, 2025, 47(11): 1-14.

[13] 李洋. 增量学习方法研究及在雷达目标识别中的应用[D]. 【待补充：
单位/年份】

[14] 张永权, 朱英浩, 苏镇镇, 等. 基于DLSTM与RCS特征融合的多机动目标
跟踪[J]. 西安电子科技大学学报. 【待补充：年份/卷期/页码】

[15] 罗娇. 复杂背景下无人机多特征联合检测方法研究[D]. 【待补充：单位/
年份】

[16] 王瑶瑶. 低速小型无人机气动特性和RCS计算分析[D]. 哈尔滨: 哈尔滨
工程大学, 2016.

[17] 黄勇, 孙嗣良, 张鑫鹏. 无人机动态RCS测量及数据统计分析[J].
航天测控技术, 2011. 【待补充：卷期/页码】

[18] 田鹤, 王吉儿, 殷红成, 等. 基于RCS特性统计分布的编队无人机群目标
运动状态识别[J]. 信号处理, 2025. 【待补充：卷期/页码】

[19] 赵腾飞, 门涛, 郭伟娜, 等. 基于无人机的雷达目标RCS标定方法研究
[J]. 现代雷达, 2021. 【待补充：卷期/页码】

[20] 丁晓东, 刘毅, 李为民. 基于动态RCS的无人机航迹实时规划方法研究
[J]. 系统工程与电子技术, 2008. 【待补充：卷期/页码】

[21] 张宝贤. 等离子体包覆下典型目标电磁散射特性研究[D]. 西安: 西安
电子科技大学. 【待补充：年份】

[22] 张艳艳. 等离子体包覆目标电磁散射特性研究[D]. 西安: 西安电子科技
大学, 2019.

[23] 李岳锋, 杨青真, 高翔, 等. 基于迭代物理光学和等效边缘电流方法的
S形进气道雷达散射截面研究[J]. 推进技术, 2013. 【待补充：卷期/页码】

[24] 张琼杰. 动态等离子鞘套信道空时域特性与自适应编码研究[D]. 西安:
西安电子科技大学. 【待补充：年份】

[25] 赵东生. 等离子鞘套包覆目标雷达探测假目标抑制技术[J]. 电子科技,
2026. 【待补充：卷期/页码】

[26] 董文双. 雷达探测等离子体鞘套目标仿真研究[J]. 现代雷达, 2026.
【待补充：卷期/页码】

[27] 李小平. 动态等离子鞘套信道相干时间估计算法与实验验证[J].
航空学报, 2025. 【待补充：卷期/页码】

[28] 张海峰, 等. 等离子体鞘套包覆钝锥一维距离像研究[C]. 西安: 西安
电子科技大学, 2022. 【待补充：会议名称/页码】

[29] 刘鑫. 基于等离子体喷射的高速飞行器一维距离像干扰技术研究[D].
西安: 西安电子科技大学, 2024.

[30] 李海燕. 基于时域有限差分的时变运动等离子体目标的电磁散射研究
[D]. 合肥: 安徽大学, 2024.

[31] 杨小翠. 时变等离子体鞘套中EHF通讯信号的传输特性[D]. 【待补充：
单位/年份】

[32] 刘兴鹏. 太赫兹波在时变等离子体中的频谱变化[J]. 【待补充：刊名/
年份/卷期/页码】

[33] 李应乐, 等. 太赫兹波在磁化等离子体中的3维传播与衰减特性[J].
现代应用物理, 2026. 【待补充：卷期/页码】

[34] 牛越. 大功率感应耦合等离子体发生器放电机理及特性分析[D]. 西安:
西安电子科技大学, 2026.

[35] 陈行勇, 等. 基于旋翼微动雷达特征的空中目标识别[J]. 系统工程与
电子技术, 2006, 28(3): 372-375.

[36] 李林森. 基于窄带雷达回波的旋翼参数估计及地面目标分类方法研究
[D]. 【待补充：单位/年份】

### C.2 国际文献（查新记录 #8/#9 已核实书目）

[37] QIAN B, XIA Z. Simulation of scattering by a rotating hypersonic
object with plasma sheath[C]//2015 IEEE International Conference on
Computational Electromagnetics (ICCEM). Hong Kong: IEEE, 2015: 258-260.
[DOI: 10.1109/COMPEM.2015.7052626]

[38] BIAN Z, LI J, GUO L. Simulation and feature extraction of the
dynamic electromagnetic scattering of a hypersonic vehicle covered with
plasma sheath[J]. Remote Sensing, 2020, 12(17): 2740.
[DOI: 10.3390/rs12172740]

[39] TANG Z, et al. Parity recognition of blade number and manoeuvre
intention classification algorithm of rotor target based on micro-Doppler
features using CNN[J]. Journal of Systems Engineering and Electronics,
2020. 【待补充：作者全序/卷期/页码】[DOI: 10.23919/jsee.2020.000062]

[40] SHELEG A, VOVCHUK D, GEYMAN S, et al. Artificial micro-Doppler
flashes for aerial vehicle identification: drone vehicle identification
number via blade coding[J]. IEEE Transactions on Radar Systems, 2026.
[DOI: 10.1109/trs.2026.3698253]

[41] PETERVARI R, KARL S, WAGNER A, et al. Radar characterization of
hypersonic wake plasma in a high-enthalpy shock-tunnel flow: RCS,
micro-doppler and electron-density analysis[J]. Aerospace Science and
Technology, 2026, 172: 111682. [DOI: 10.1016/j.ast.2026.111682]

[42] XIE Y, LI X, SHEN F, et al. Analysis of inverse synthetic aperture
radar imaging in the presence of time-varying plasma sheath[J]. Plasma
Science and Technology, 2022, 24(3): 035002.
[DOI: 10.1088/2058-6272/ac1d98]

[43] CHEN X, et al. Modeling method for intra-pulse radar echo of
time-varying plasma sheath[J]. Plasma Science and Technology, 2026,
28(5): 055301. [DOI: 10.1088/2058-6272/ae5b51]

[44] VANĚK S, GÖTTHANS J, GÖTTHANS T. Micro-Doppler effect and
determination of rotor blades by deep neural networks[C]//2022 32nd
International Conference Radioelektronika. IEEE, 2022: 1-6.
[DOI: 10.1109/radioelektronika54537.2022.9764934]

[45] REGEV N, YOFFE I, WULICH D. Classification of single and multi
propelled miniature drones using multilayer perceptron artificial neural
network[C]//International Conference on Radar Systems (Radar 2017).
IET, 2017. [DOI: 10.1049/cp.2017.0378]

[46] HANIF A, et al. Micro-Doppler based target recognition with radars:
a review[EB/OL]. TechRxiv, 2021. [DOI: 10.36227/techrxiv.17133611]

[47] LI W, XIONG B, KUANG G. Target classification and recognition based
on micro-Doppler radar signatures[C]//2017 Progress in Electromagnetics
Research Symposium - Fall (PIERS-FALL). Singapore: IEEE, 2017:
1679-1684. [DOI: 10.1109/PIERS-FALL.2017.8293404]

[48] SUN Z, LIU Z, LIN X. Radar target recognition based on micro-Doppler
effect[C]//2006 8th International Conference on Signal Processing.
IEEE, 2006. [DOI: 10.1109/ICOSP.2006.345895]

[49] BAI B, DING D, LI Y, et al. A radar detection method of
plasma-sheath-covered target based on the improved keystone algorithm[J].
Remote Sensing, 2022, 14(19): 4869. [DOI: 10.3390/rs14194869]

[50] BIAN Z, LI J, GUO L. ISAR imaging analysis of a hypersonic vehicle
covered with plasma sheath[J]. IEEE Transactions on Geoscience and Remote
Sensing, 2022, 60: 2002413. [DOI: 10.1109/TGRS.2021.3112801]
