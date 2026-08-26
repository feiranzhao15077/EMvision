# EMVision（电磁慧眼）：低空目标电磁散射仿真与智能识别

> 项目名：电磁慧眼（EMVision）——用电磁波给目标"画像"：FDTD 精确求解
> 散射（EM），AI 识别目标（Vision），一条链路从物理到智能。
> 工程目录 `em-sense/` 为项目代号，保持不变。

一个面向考研复试的**计算电磁学 + 智能感知**项目。从零实现 2D TMz 时域
有限差分（FDTD）电磁散射求解器，用 PEC 圆柱的 Mie 级数解析解完成严格
验证，在此基础上扩展等离子体鞘套、复杂目标建模与 AI 识别。
项目定位：展示"物理建模 → 数值方法 → 解析验证 → 工程实现"的完整
科研链路，对应西安电子科技大学物理学院"电波传播与散射 / 目标与环境
电磁特性 / 智能感知"方向（无线电物理、等离子体物理、低空技术与工程
等学科的多位导师）。

> 全部 RCS 为 **2D TMz 单位长度量（dB·m）**，不是 3D dBsm；
> 与"无人机/类 HTV-2"类比时只做定性对照。

## 📊 项目流程图

全链路六层结构：物理建模 → 鞘套规律 → 目标与回波 → 智能识别 →
验证与特征域 → 工程资产（图源见 [docs/项目流程图.md](docs/项目流程图.md)）。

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
figs["🗂️ 49 图 / 19 JSON 缓存 / 23 测试"]
        review["🔍 多轮审稿闭环"]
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

## 当前里程碑（2026-08-12，审稿修复轮后）

### 1D FDTD 基础（已验证）
- CPML 吸收边界：脉冲进入吸收层后衰减 **-47 dB**；
- 介质半空间反射：实测 0.3396 vs Fresnel 理论 0.3333，误差 **1.9%**。

### 2D TMz FDTD 电磁散射（已验证）
- Yee 网格 + CPML + 总场/散射场（TF/SF）平面波注入 + 近场-远场变换（NFFF）；
- **近场验证**：散射电场与 Mie 解析近场逐点对比，幅度比 0.984、相位散布约 0.1 rad；
- **远场 RCS 验证**（PEC 圆柱，半径 0.1 m，入射 2-4 GHz）：

| 频率 | k0a | 平均误差 | 中位误差 | 最大误差 |
|---|---|---|---|---|
| 2.0 GHz | 4.19 | 0.47 dB | 0.41 dB | 1.16 dB |
| 3.0 GHz | 6.29 | 0.58 dB | 0.58 dB | 1.43 dB |
| 4.0 GHz | 8.38 | 0.65 dB | 0.54 dB | 1.93 dB |

> 网格分辨率 20 cells/λ，PEC 边界为阶梯近似；误差主要来自阶梯边界与
> 数值色散，符合 FDTD 常规水平。

### 介质圆柱扩展（已验证，已知难点如实披露）
- FDTD 支持空间变化介电常数（亚网格面积平均等效 εr）；
- εr=4 无损介质圆柱 RCS 对 Mie（30 cells/λ）：

| 频率 | 平均误差 | 中位误差 |
|---|---|---|
| 2.0 GHz | 4.27 dB | 3.29 dB |
| 3.0 GHz | 2.14 dB | 1.27 dB |
| 4.0 GHz | 3.56 dB | 3.08 dB |

> 介质体 RCS 精度低于 PEC（介质边界对有效半径敏感，已知难点；
> 亚网格平均已改善）。摘要口径按对象分列，不做笼统"<1 dB"声明。

### Drude 等离子体平板（已验证）
- 1D FDTD + 辅助微分方程（ADE）：∂J/∂t + νJ = ε0ωp²E（ωp、ν 均 rad/s）；
- 平板透射/反射系数 T(ω)、R(ω) 与解析 Airy 公式对比：
  - T 误差：平均 **0.08 dB**（中位 0.02 dB）；
  - R 误差：平均 **0.46 dB**（中位 0.14 dB）；
- 物理图像：ωp=2π×5 GHz 等离子体层，低于 5 GHz 强反射（T≈0.05，
  通信"黑障"），高于 5 GHz 逐渐透明（T≈0.9）。

### 2D 等离子体目标（已验证 + 应用展示）
- 自研复参数贝塞尔函数（幂级数 + 积分表示），实现等离子体圆柱复参数 Mie；
- 等离子体圆柱 RCS 对 Mie（ωp=2π×5GHz，ν=2π×2GHz，30 cells/λ）：
  4/6/8 GHz 中位误差 0.96 / 0.53 / 0.48 dB；
- 等离子体包覆 PEC 圆柱（核 5 cm + 鞘 5 cm）：RCS 随电子密度变化，
  fp 低时近透明≈裸 PEC，fp 高时鞘套主导散射。

### 无人机目标建模（阶段 2）
- 顶视图 X 形四旋翼：圆角机身 + 4 条 45° 机臂 + 4 个旋翼盘，
  亚网格面积占比栅格化，支持绕 z 轴偏航旋转；
- 0° 偏航 RCS 对称性自检（平均 0.53 dB）；
- 单站 RCS 随偏航角变化（6 GHz，-90°）：0°=90°（1.89 dB·m），
  45° 峰值（8.83 dB·m）——X 形构型正对入射时背向散射最强。

### 等离子体鞘套参数扫描（阶段 1 收官）
- 对"PEC 核 5 cm + 等离子体鞘 5 cm"目标做 6×6 参数扫描
  （fp∈{2,4,6,8,12,16 GHz} × ν∈{0.2,0.5,1,2,4,8 GHz}，入射 6 GHz，
  45 cells/λ）；
- **三区非单调规律（定量图）**：RCS 随电子密度 fp 变化：
  - 透明区（fp<f）：近透明，RCS 接近裸目标（约 -10~-12 dB·m）；
  - 截止吸收区（fp≲f 且 ν 足够大）：RCS 凹陷（最深 -28.7 dB·m
    @ fp=4 GHz, ν=8 GHz；深度随 ν 增大）；
  - 反射主导区（fp>f）：鞘套呈类导体，散射面外移，RCS 回升并超裸
    目标约 6 dB（低碰撞频率 ν≲1 GHz 时平台 -3~-5 dB·m；ν 增大平台
    降至约 -8~-9 dB·m）；
- ν 维度：真实范围内碰撞频率增大 → 吸收增强 → RCS 单调下降
  （最大降幅约 19 dB @ fp=4 GHz）；
- 物理意义：鞘套对雷达可探测性是"双刃剑"——既能屏蔽目标，也能
  增强回波；雷达频段与电子密度剖面共同决定探测难度；
- 图：fig14-17；数据：data/sweep_plasma_results.*。

### 旋翼微多普勒（阶段 2 收官）
- 叶片积分回波 s_nm(t)=L·sinc[2πLp(t)/λ]·exp(-j4π[R_n+0.5Lp(t)]/λ)；
- 三个验证点全部通过：
  - 点散射子（叶尖）最大瞬时频率 = 4πfLsinβ/λ，误差 ≤1%
    （频率分辨率限制，固定参数打印 0.000%）；
  - 2 叶片闪烁频率 = M·f_rot：实测 200 Hz，理论 200 Hz；
  - 频谱梳状间隔 = M·f_rot：实测 200 Hz，理论 200 Hz；
- 四旋翼时频图（35 GHz、β=60°、转速 90~105 Hz）：四条正弦微多普勒
  轨迹 + 机身直流线，不同转速 → 不同带宽，即"微动识别"特征。

### AI 识别基线（阶段 3 启动）
- 任务：按旋翼叶片数（2/3/4）分类微多普勒回波（750 样本，
  随机转速 60-120 Hz、叶片长 5-12 cm、载频 10/24/35 GHz、SNR 5-30 dB）；
- 7 维可解释特征：闪烁频率、多普勒带宽、包络均值/标准差/峰度、
  频谱熵、直流占比；
- **纯 NumPy 手写分类器**（无 sklearn/torch）：
  - Softmax 回归（基线）：单次 **92.0%**；MC（8 次）89.2±1.8%；
  - 两层 MLP（ReLU+softmax，手写反向传播+动量）：单次 **93.3%**；
    MC（8 次）**92.7±1.9%**（95% CI 91.3~94.0）；
- **鲁棒性曲线**（fig25，固定 SNR 独立评估）：SNR=5 dB 时 MLP 94.7%
  （该配置与基线混合 SNR 数据集不同，不作直接数值比较）；
- 物理歧义：高速 2 叶片 ↔ 低速 4 叶片（闪烁频率相同），MLP 用带宽/
  峰度特征部分缓解；
- 数据生成/划分/模型全部固定种子，可逐位复现。

### 创新方向 A：鞘套 × 旋翼微多普勒（查新后立项）
- 查新口径：已读 36 篇 CNKI + 国际库检索（IEEE/Elsevier/MDPI/arXiv 网页
  定向 + CrossRef/arXiv API 正式检索）范围内未见该组合（查新记录 #8/#9，
  2026-08-15）；相邻工作已披露（Qian-Xia 2015 旋转高超微多普勒提取、
  Petervari 2026 尾迹等离子体 RCS/微多普勒实验、Bian 2020 DRCS 分类、
  Tang 2020 桨叶数奇偶识别、Sheleg 2026 叶片编码识别、时变鞘套
  ISAR/脉冲内回波线）；
- 复合回波：s_plasma(t) = T(f0)²·s_rotor(t)，T 为 1D Drude 平板单程
  透射复系数（解析解，已 FDTD 验证）；窄带、平板在前近似（边界见
  技术报告 2.7）；
- **发现 1**：闪烁频率对鞘套幅度衰减稳健（200 Hz 不变）；
- **发现 2**：识别退化主要来自有效信噪比挤压（**SNR 匹配对照 fig40
  证实，MC n=6**：鞘套条件与等有效信噪比干净条件识别率总体重合，
  平均绝对差 0.012±0.004；极端档 fp=14 GHz 两条件均跌至随机附近，
  配对差 +3.1±2.4 pp，方向为鞘套不劣于匹配）；
- 数字（均匀峰值平板口径 = 保守上限）：71 km 工况（fp=9.5 GHz，
  18.2 dB）单次 92%、MC 95.8±0.9%；fp=12 GHz（41.5 dB）单次 48.7%、
  MC 52.3±3.3%；
- **双口径修正**：分层/RMS 为真实口径，fp=12 GHz 分层 99.3±0.7%
  （fig39，MC）——"高 fp 失效"是保守下限；
- 注意口径：fig18 的"增强 3.88 dB"是共形壳 FDTD @6 GHz 结果，与
  本节的平板模型 @10 GHz 相互独立，引用必须带模型标签。

### 创新方向 C：时变鞘套 × 微多普勒（反直觉结论）
- 模型：fp(t)=fp0·(1+m·sin2πf_mod·t) → T(t)² 时变复合回波；
  相干时间 τ_c≈1/f_mod（李小平 2025 实验结论）；
- **反直觉发现**：闪烁频率特征对乘性时变调制**稳健**——波动
  20 Hz~5 kHz（τ_c 从 50 ms 到 0.2 ms），叶片数识别率全程
  93.9±1.9%~99.0±0.7%（MC n=6，mean±SD）；
- 归因：闪烁频率提取自包络 FFT 峰位，乘性调制不改变峰位；真正杀死
  识别的是静态衰减对有效信噪比的挤压（方向 A），而非时变调制本身——
  特征选择比信道补偿更关键。

### 距离像（HRRP）域：鞘套色散 vs 微多普勒（对照赵东生 2026）
- 宽带散射中心模型 + 鞘套逐频点色散 T(f)²，IFFT + Hann 窗 → 距离像；
- **现象**：静态鞘套以主峰衰减 + 展宽为主（fp=9.5 时 17 dB，
  PSLR -40.5→-39.2 dB）；显著假目标需要**时变**鞘套（赵东生场景，
  见 fig33）；
- **识别退化**（SNR=30 dB，单次）：峰值计数 97.0%→51.0%（fp=9.5）→
  18.7%（fp=12/14）；原始 HRRP+MLP 87.5%→45.0%→32.5%→30.8%；
- **对比结论**：HRRP（相位相干）对色散敏感 vs 微多普勒（包络）稳健
  → 多特征融合识别动机。

### 识别率三维曲面：fp × ν × SNR（fig32）
- 105 工况（fp 7 × ν 5 × SNR 3，每格 450 样本，80/20 划分训练 360/
  测试 90，单次 seed=0，失效=识别率<50%），数据
  recognition_surface.npz + meta JSON；
- fp≤6 GHz 98~100%；fp=8 GHz 97~99%（低 SNR/高 ν 一格 85.6%）；
  fp=9.5 GHz（71 km）出现明显 SNR 依赖；fp≥12 GHz 跌至随机附近
  （fp=12 46.7~61.1%、fp=14 45.6~55.6%），按 acc<0.5 定义约半数格
  失效，并非"全失效"；
- 失效区平均衰减随 SNR 右移：41.0（5）→ 47.4（10）→ 56.1（20）dB，
  识别率悬崖与鞘套衰减等值线（10/20/30/40 dB）重合。

### 时变鞘套 × HRRP：已读范围内首验（fig33）
- 频率扫描期间 fp(t) 逐频点波动 → 距离像相位相干性被破坏；
- f_mod=5 kHz：PSLR -39.2→-0.9 dB（假目标增强 38.3 dB，在模型中
  再现赵东生描述的时变假目标现象）；
- 特征对比：HRRP 识别 53.3%→13.3%（单次）vs 微多普勒 93~100%
  （单次；任务/SNR
  不同，方向性对比；匹配对照见 fig35）；
- 指标说明：fig33(b)"目标邻域峰值变化"在 10 m±0.5 m 窗口内计算，
  f_mod≥1 kHz 时为负——时变鞘套在目标邻域产生强于静态主瓣的假目标；
- 数据缓存：data/hr_timevarying_results.json。

### 全波验证：FDTD 共形等离子体壳包覆无人机（fig34，复核 I1）
- 复核发现缺口：FDTD 此前不支持"鞘套包覆任意目标"，现支持任意几何
  PEC 核 + 共形等离子体壳（膨胀核−核）；
- 碰撞频率统一按 rad/s（2π·2 GHz），与解析参考同物理条件；
- 结果（2D 单位长度，@6 GHz）：裸机 4.29 dB·m，fp=9.5 时 4.59，
  fp=12 时 5.03，不透明 PEC 外边界 10.86——共形壳 RCS 不随 fp 崩塌；
  解析"平板 T²"在高 fp 预测崩塌 → **平板近似对共形壳不适用**
  （模型边界诚实披露）；
- 数据缓存：data/drone_plasma_shell.json。

### 多特征融合实验（fig35，复核 I2）
- 四分类 = 旋翼叶片数（2/3）× 机身散射中心数（2/3）；
- 结果（SNR=20 dB，单次）：
  | 方案 | 无鞘套 | 71 km 鞘套 |
  |---|---|---|
  | 微多普勒单通道 | 54.2% | 54.2%（稳健） |
  | HRRP 单通道 | 40.3% | 25.0%（退化） |
  | 特征拼接融合 | **78.5%** | 42.4%（被拖累） |
- **关键发现**：无鞘套时融合显著优于单通道（互补性成立）；但鞘套下
  拼接融合被损坏的 HRRP 通道拖累 → 需要可靠性加权/决策级融合；
- MC（6 次）：无鞘套 76.7±3.3%（配对差 +27.3±6.6）；鞘套下
  48.6±5.4 ≈ 微多普勒 48.4±3.4（配对差 +0.2±6.0，收益被抹平）——
  统计上稳健的结论是"融合收益被抹平，需可靠性加权"（配对差区间
  覆盖 0，统计口径与 n 定义见技术报告 2.8）。

### Monte-Carlo 统计（fig36，复核 I4）
- 所有关键识别率带 mean±std（data/recognition_stats.json，附 95% CI）：
  - 叶片数分类（8 次）：Softmax **89.2±1.8%**、MLP **92.7±1.9%**
    （识别链路已固定种子，可逐位复现）；
  - 透过鞘套（6 次）：fp=0/8/9.5/12 GHz →
    99.2±0.7 / 99.2±0.8 / 95.8±0.9 / 52.3±3.3%；
  - 融合（6 次）：无鞘套 76.7±3.3%；鞘套下 48.6±5.4 ≈ 微多普勒
    48.4±3.4；
- 注：单次与 MC 采用同一协议（250/类、epochs=200、不同种子），
  数值可直接对照，以 MC 均值±标准差为主口径。

### 网格分辨率研究（fig37，复核 I5）
- PEC 圆柱（2/3/4 GHz）与等离子体圆柱（4/6/8 GHz）的 RCS 误差随
  cells/λ 变化（边距按波长缩放避免混淆）；
- 误差稳定在 **0.4~0.9 dB 平台**，不随分辨率单调下降——这是 FDTD
  阶梯近似的真实特性（有效半径振荡），需共形边界才能突破；
- 与答辩口径第 21 条一致。

### 分层鞘套模型（fig38，复核 I3）
- 新增 ABCD 转移矩阵 TMM（单层与 Airy 解析解一致，误差 <1e-8），
  支持电子密度分层剖面（参照 NASA RAMC 形态：近壁面峰值、向外衰减）；
- **关键修正**：均匀"峰值"近似高估衰减 3-4 倍（6 GHz：42.8 vs
  11.3 dB；10 GHz：18.2 vs 4.4 dB）；均匀 RMS ≈ 分层（11.1 vs 11.3）；
- 剖面族敏感性：指数 2~5 × 层数 10~40，6 GHz 分层衰减 9.0~16.1 dB、
  10 GHz 3.6~5.9 dB——"RMS≈分层"在假设剖面族内成立（fig38 阴影带，
  data/layered_sensitivity.json）。

### 分层修正实验（fig39，复盘 I6，MC 版）
- 三种模型重跑"透过鞘套识别率 vs fp"（SNR=10 dB，6 次重复）：
  | fp 峰值 | 均匀峰值 | 均匀 RMS | 分层 TMM |
  |---|---|---|---|
  | 9.5 GHz | 18.2 dB / 95.8±0.9% | 3.0 dB / 99.1±0.6% | 4.4 dB / 99.0±0.6% |
  | 12 GHz | 41.5 dB / 52.3±3.3% | 5.5 dB / 98.9±0.6% | 9.1 dB / 99.3±0.7% |
  | 14 GHz | 61.0 dB / 54.3±5.2% | 9.5 dB / 99.2±0.6% | 14.6 dB / 98.1±1.0% |
- **结论修正**：均匀峰值近似把"识别失效边界"错误左移；真实分层剖面
  下即使 fp 峰值远超载频，识别率仍 98%+——方向 A 的"高 fp 失效"是
  保守下限，报告/答辩须给双口径。

### SNR 匹配对照（fig40，MC n=6，审稿修复新增）
- 设计：(a) 鞘套衰减 + 固定噪声；(b) 无鞘套 + 相同有效 SNR 噪声；
- 结果（n=6，mean±SD）：平均绝对差 0.012±0.004；fp=9.5 GHz
  95.8±0.9% vs 95.3±0.9%；fp=12 GHz 52.3±3.3% vs 51.7±3.3%；
  fp=14 GHz 54.3±5.2% vs 51.2±5.2%（配对差 +3.1±2.4 pp、CI 不覆盖
  0，两条件均已跌至随机附近，方向为鞘套不劣于匹配）；
- 结论：识别退化由有效信噪比决定，标量色散不额外破坏特征
  （data/snr_matched_control.json）。

### 成果整理（阶段 4 启动）
- 证据链核对表：docs/证据链核对表.md（结论 ↔ 图/数据/测试 ↔ 口径与边界）；
- 技术报告骨架：docs/技术报告/技术报告-EMVision.md（章节 + 验证表 +
49 图清单 + 复现命令）；
- 复试问答清单：docs/复试答辩问答清单.md（56 题，按模块分组，
  含审稿修复新增口径）；
- 审查归档：docs/review/（资料包、R1/R2/R3 审稿报告、交叉综合）。
- 交接说明：docs/交接说明.md（新对话/新模型快速接手，含开场指令）。

### 3D 高频散射可行性原型（阶段 5 启动，fig41）
- 路线判断：无人机在 10~35 GHz 是电大目标，全波 3D FDTD 网格爆炸，
  行业标准是高频近似（物理光学 PO）；微多普勒模型本身已是 3D 运动学，
  缺的是 3D 散射截面这一块；
- **原型验证闭环**：
  1. 3D PEC 球 Mie 精确解（`src/mie3d.py`）经光学定理自校验
     （C_ext=C_sca，相对差 <1e-9）；
  2. PO 面片求解器（`src/po3d.py`，UV 球网格 + 照亮区面片积分）与
     连续 PO 积分一致（<0.1%）；
  3. PO vs Mie 背向 RCS：ka=5/10/20/40 误差 -2.0% / -1.8% /
     -0.1% / +1.4%，并收敛到高频极限 πa²；
- 数据：data/po3d_sphere_results.json；图：fig41；
- 结论：3D PO 路线成立，网格需面片约 λ/8 级；下一步是 3D 无人机
  三角网格 + PO RCS 方向图 + 接入识别管道。

### 3D 无人机网格与 PO RCS（阶段 5.1/5.2 完成，fig42-43）
- 范围声明：本节为高频近似可行性原型——PO 一阶 + 图元盒体网格 +
  实心旋翼盘，RCS 数字为原型量级而非工程保真（边界见技术报告 4.18）；
- `src/target3d.py`：解析图元组装的 3D 四旋翼三角网格（机身盒 +
  4 条 45° 机臂 + 4 电机 + 4 旋翼盘，272 顶点 / 492 面片），
  显式外向法向，支持姿态旋转；
- PO 面片相位用面内 32×32 子分（≈λ/5.7），新增平板解析锚点
  σ=4πA²/λ²（误差 <1e-6）；
- 背向 RCS（10 GHz）：随偏航 -44.2~-10.7 dBsm、随俯仰
  -27.5~-10.7 dBsm，符合小型四旋翼量级；
- 简化披露：旋翼实心盘近似、PO 一阶（无多次散射/边缘绕射）；
- 数据：data/drone3d_rcs.json；图：fig42（网格）、fig43（RCS）。
- 展示精修（仅可视化，不进仿真）：scripts/drone_refined_viz.py 生成
  docs/assets/refined_drone_preview.png（三层机身 / 八棱机臂 /
  电机轴 + 桨叶 / 起落架 / 云台相机，1 094 顶点 / 1 944 面片），
  不写数据缓存、不参与 PO/识别，不影响本节 RCS 数字。

### 3D 等离子体因子与 RCS 识别（阶段 5.3/5.4 完成，fig44）
- 范围声明：本节沿用均匀层 |T|⁴ 保守上限口径（技术报告 4.19），且
  wing 类含盒体平板镜面伪影（技术报告 4.18），识别数字为原型量级；
- 等离子体 3D 化：均匀层往返因子 |T|⁴（与 2D 方向 A 同口径）；
- 3D 特征接入识别：三类目标（四旋翼/固定翼/球）的 RCS-偏航序列
  （36 点）作特征，固定噪声地板（-40 dBsm，工程设定、无实测标定）下
  训练 MLP；
- 结果（6 次重复 mean±std）：fp=0/8/9.5/12/14 GHz →
  100.0±0.0 / 100.0±0.0 / 99.4±0.6 / 63.9±2.4 / 37.6±4.6%——
  3D 侧的退化模式与 2D 的"有效信噪比挤压"机制一致
  （固定噪声地板下衰减→有效 SNR 挤压→识别退化；本实验为一致性
  推断，非匹配对照）；
- 模型修正记录：均匀标量衰减不改变序列形状，必须先叠加固定噪声
  地板才有退化（见进度记录）；
- 噪声模型稳健性（fig45）：固定地板/χ²/对数正态三协议退化趋势一致
  （高 fp 档 38~48%），χ²/对数正态参照黄勇 2011 动态 RCS 统计；
- 噪声地板电平敏感性（fig46，data/drone3d_floor_sensitivity.json）：
  -50/-45/-40/-35/-30 dBsm 五档扫描，-40 dBsm 档与头条数字确定性一致
  （最大偏差 0.00 pp）；方向性结论（fp=9.5 高位、fp≥12 下降）对地板
  电平稳健，fp≥12 段定量数值依赖地板设定、仅作示意性参考；
- 数据：data/drone3d_recognition.json / drone3d_floor_sensitivity.json；
  图：fig44。

### 独立求解器交叉验证（阶段 6 启动，fig47）
- 用开源全波 FDTD（openEMS v0.0.35-110）独立复算 PEC 球背向 RCS，
  与自研 Mie 级数解（src/mie3d.py）逐频点对账；
- 教程尺度（a=0.2 m，ka≤4.2，λ/20）：中位 |Δ| = 0.342 dB（PASS）；
- 项目尺度（a=0.05 m，ka≈9.4~11.5）网格收敛：λ/20 → 1.20 dB、
  λ/25 → 0.72 dB、λ/30 → 0.36 dB（PASS，< 0.5 dB 验收线）——
  验证自研求解器经独立全波求解器交叉验证，且误差随网格收敛；
- 数据：data/openems_crosscheck.json；脚本：scripts/demo_openems_crosscheck.py
  （需 Python 3.11 + openEMS，见 docs/validation/openEMS安装指南.md）。

### openEMS 3D 全波：Drude 共形壳球（阶段 6，fig48）
- 独立全波复算"PEC 核 50 mm + 共形等离子体壳 20 mm"在 6 GHz 的背向 RCS，
  扫电子密度 fp=0/4/6/9.5/12 GHz（ν=2.4 GHz，与 71 km 工况一致）；
- 结果呈非单调过渡：fp=0 近裸核（-21.9 dB·m²）→ fp=4/6 吸收谷
  （-25.8/-25.7）→ fp=9.5/12 回升逼近外边界 PEC 极限（-21.7/-20.7），
  与 2D fig34 的"透明→不透明"图像一致；
- 与平板 |T|⁴ 近似对照：fp≤6 GHz 区间共形壳吸收略深于平板近似
  （-1~-3 dB），fp≥9.5 后平板近似严重高估衰减（共形壳受不透明极限约束，
  不会低于外边界 PEC），量化了共形曲率效应；
- 关键工程发现：openEMS v0.0.35 EC-FDTD 的 Drude 需 TimeStepFactor=0.2
  保证稳定（默认 CFL 步长下高 fp 发散）；
- 解析升级：新增涂层球 Mie 解析解（src/mie_coated.py，PEC 核+Drude 壳），
  与 openEMS 全波对账中位偏差 0.90 dB、最大 1.39 dB（λ/20 网格阶梯偏差），
  趋势完全一致，基准 2 达到"解析解对账"强度；
- 数据：data/openems_plasma_shell.json；脚本：scripts/demo_openems_plasma_shell.py。

### openEMS 3D 全波：四旋翼共形等离子体壳（阶段 6，fig49）
- 用 openEMS 图元重建 src/target3d 同构型四旋翼（机身+4 机臂+电机+旋翼盘），
  PEC 核 + 共形 Drude 壳（30 mm），6 GHz 鼻向背向 RCS 扫 fp=0/6/9.5/12 GHz；
- 结果（dBsm）：fp=0 → -1.42、fp=6 → -3.65（吸收谷）、fp=9.5 → +0.99、
  fp=12 → +1.60——与 2D fig34 的"透明→吸收谷→不透明回升"趋势一致；
- 与 3D PO（一阶近似，-7.58 dBsm）对照：全波 FDTD 高 4~6 dB（边缘绕射/
多次散射），如实披露 PO 适用范围；y=0 对称面 PMC 与全域对照差约 1.2 dB
（含不同收敛档位）；
- 工程处理：openEMS pyd 析构缺陷（崩溃/死锁）用"子进程 + os._exit"隔离；
- 数据：data/openems_drone_shell.json；脚本：scripts/demo_openems_drone_shell.py。

### CST Studio Suite 2024 独立全波交叉验证（阶段 6，MLFMM，2026-08-25）

- 用商业全波求解器 CST 2024（HF IntegralEq / MLFMM 迭代）复算 3D 四旋翼
  单站 RCS（10.01 GHz、θ=90° 水平入射、垂直极化、36 方位），几何与 PO
  严格同一份 STL（492 面片，约 1:4 缩比，电机对角线 ≈0.11 m）；
- 镜面方向（0/90/180/270°）PO 与 CST 绝对差 0.32/0.91/0.27/0.91 dB
  （≤1 dB）；离轴方向一阶 PO 与全波存在系统性差异（平均 ≈10.9 dB、
  Pearson ≈-0.58），定量 RCS 以全波为准，PO 仅作镜面级交叉参考（如实披露）；
- 数据：docs/validation/cst_po_crosscheck.json；对比图：
  docs/assets/cst_po_crosscheck.png；脚本：scripts/cst_po_crosscheck.py
- 多频点扩展（2026-08-26）：6/8/10.01/12/14 GHz × Eθ × 36 方位；CST 值全部原生 GetList 提取（无标定），10.01 GHz 与检查点/ASCIIExport 双对照 ≤0.11 dB；
  结论：PO 一阶近似的镜面可用性频率敏感——仅 10.01 GHz（≈3.7λ）≤1 dB，其余频点差异来自 PO 干涉零深（如 8 GHz 鼻向 -35.8 vs CST -16.7）与
  2.2~2.9λ 共振区效应；定量 RCS 以全波 CST 为准；数据：docs/validation/cst_multi_freq_native.json 与
  cst_multi_freq_crosscheck.json；脚本：scripts/cst_native_rcs_getlist.py 与 cst_multi_freq_crosscheck.py。
- 双极化/俯仰抽查（2026-08-26）：Eφ（θ=90°）5 频点 + 俯仰 60°（10.01/14 GHz），全部原生提取；
  结论：PO 仅近水平 Eθ 且 ≈3.7λ 镜面可用——Eφ 仅 90/270° 部分吻合（≤0.7 dB）、180° 后向差 15~29 dB，俯仰 60° 全面失效（平均差 ≈19 dB）；定量 RCS 以全波 CST 为准；
  数据：docs/validation/cst_stage2_crosscheck.json；脚本：scripts/cst_stage2_analysis.py。
- 第 3 步（2026-08-26）：CST 全波四旋翼 RCS 序列接入 3D 识别（对照 PO）；对照组精确复现官方头条，
  全波序列下识别率 100/100/96.7±1.5/63.1±2.7/36.2±6.1%——高 fp 退化趋势与 2D 有效 SNR 机制一致，fig44 结论稳健；数据：docs/validation/cst_3d_recognition.json；脚本：scripts/cst_3d_recognition.py。
  （Python 3.11 + numpy/matplotlib，无需 CST）；原始 CST 工程与检查点：
  cst_work/。

## 项目结构

```
em-sense/
├── README.md
├── requirements.txt          # numpy + matplotlib（纯本地可跑，无 SciPy 依赖）
├── data/                     # 参数扫描/统计/识别数据（19 个 JSON 缓存 + 3 个 npz）
├── src/
│   ├── constants.py          # 物理常数
│   ├── bessel.py             # 纯 NumPy 贝塞尔函数（Miller 递推 + 积分表示）
│   ├── mie_cylinder.py       # PEC/介质/等离子体圆柱 Mie 解析解
│   ├── mie3d.py              # 3D PEC 球 Mie 精确解（光学定理自校验）
│   ├── po3d.py               # 3D 物理光学（PO）面片背向 RCS
│   ├── fdtd1d.py             # 1D FDTD（CPML、介质反射）
│   ├── fdtd2d.py             # 2D TMz FDTD + TF/SF + NFFF + RCS + Drude ADE
│   ├── fdtd_plasma.py        # 1D FDTD + Drude ADE + 解析 T/R
│   ├── micro_doppler.py      # 旋翼微多普勒回波模型（叶片积分 + 点散射子）
│   ├── recognition_data.py   # 识别数据集生成（7 维特征，种子可控）
│   ├── recognition.py        # 纯 NumPy 分类器（Softmax / MLP）
│   ├── sheath_microdoppler.py# 鞘套×旋翼复合回波（窄带 T²，时变）
│   └── hr_profile.py         # 宽带一维距离像 + 鞘套色散
├── scripts/
│   ├── demo_1d.py            # 1D 演示图
│   ├── demo_2d_rcs.py        # 2D 散射/RCS 验证图
│   ├── demo_dielectric.py    # 介质圆柱 RCS
│   ├── demo_plasma.py        # 等离子体平板 T/R
│   ├── demo_plasma2d.py      # 2D 等离子体圆柱/鞘套
│   ├── demo_drone.py         # 无人机几何/散射/偏航
│   ├── demo_plasma_sweep.py  # fp/ν 参数扫描（三区规律）
│   ├── demo_real_case.py     # 71 km 真实工况对照（几何/等离子体分离）
│   ├── demo_micro_doppler.py # 微多普勒验证 + 四旋翼时频图
│   ├── demo_recognition.py   # 识别基线（混淆矩阵/特征/学习曲线）
│   ├── demo_recognition_robustness.py  # 识别率 vs SNR
│   ├── demo_sheath_microdoppler.py     # 鞘套×旋翼复合回波 + 透过识别
│   ├── demo_time_varying_sheath.py     # 时变鞘套×微多普勒（方向 C）
│   ├── demo_hr_profile.py              # HRRP 假目标 + 距离像识别
│   ├── demo_recognition_3d.py          # 识别率 fp×ν×SNR 三维曲面
│   ├── demo_hr_timevarying.py          # 时变鞘套×HRRP（fig33）
│   ├── demo_drone_plasma.py            # FDTD 共形壳包覆无人机（fig34）
│   ├── demo_fusion.py                  # 多特征融合（fig35）
│   ├── demo_statistics.py              # Monte-Carlo 统计（fig36）
│   ├── demo_convergence.py             # 网格分辨率（fig37）
│   ├── demo_layered_sheath.py          # 分层鞘套 TMM + 敏感性（fig38）
│   ├── demo_layered_recognition.py     # 分层修正识别率 MC（fig39）
│   ├── demo_snr_matched_control.py     # SNR 匹配对照（fig40）
│   ├── demo_po3d_sphere.py             # 3D PO vs Mie 可行性原型（fig41）
│   ├── demo_drone3d.py                 # 3D 无人机网格 + PO RCS（fig42-43）
│   ├── drone_refined_viz.py            # 精修四旋翼展示模型（仅可视化）
│   └── demo_drone3d_recognition.py     # 3D RCS 序列识别（fig44）
├── tests/                    # 23 个测试文件（可运行项全绿，依赖 numpy+matplotlib）
├── docs/                     # 技术报告/证据链/问答/查新/规划
└── figures/                  # 49 张成果图
```

## 运行方法

```bash
# 全量验证
python tests/test_bessel.py
python tests/test_fdtd1d.py
python tests/test_rcs.py
python tests/test_plasma.py
python tests/test_drone.py
python tests/test_sweep.py
python tests/test_micro_doppler.py
python tests/test_recognition.py
# 其余测试见 tests/ 目录（共 22 个文件；6 个含图测试需 matplotlib，见技术报告附录 B）

# 生成成果图（29 个脚本，见技术报告附录 B）
python scripts/demo_1d.py
python scripts/demo_2d_rcs.py
python scripts/demo_dielectric.py
```

## 核心数学方法（答辩必答点）

1. **FDTD / Yee 网格**：电场与磁场在空间上相差半个网格、时间上相差
   半个时间步交替更新，由 Maxwell 旋度方程直接离散。
2. **稳定性条件**：2D 中 Courant 条件 Δt ≤ Δs/(c√2)，本项目取 0.99 倍。
3. **CPML 吸收边界**：复坐标伸缩 + ψ 递推项，σ 剖面从界面 0 渐变到
   外边界最大（本项目 σ_max 按 -40 dB 反射设计）。
4. **TF/SF 平面波注入**：总场区加入射场、散射场区减入射场，用一维
   辅助阵列注入，避免平面波在边界反射。
5. **近场-远场变换（NFFF）**：在包围目标的闭合轮廓上对等效电磁流做
   DFT，再合成远场，得到双站 RCS。
6. **Mie 级数验证**：PEC 圆柱 TMz 散射有严格解析解，是 RCS 求解器
   最常用的基准。
7. **2D RCS 单位**：σ=(4/k0)|f(φ)|²，单位长度量（dB·m），非 3D dBsm。

## 已走过的坑（体现工程严谨性）

- 2D H 场更新符号：Maxwell 旋度方程中 Hx/Hy 的负号关系，写反会导致
  网格指数发散（已修复并用解析解回归验证）。
- CPML σ 剖面方向：界面处应为 0、外边界最大；反了会造成界面反射
  与不稳定。
- NFFF 中 H 场半时间步相位：H 比 E 晚 Δt/2，DFT 需补相位，否则空场
  自洽性差（从 -13 dB 改善到 -21 dB）。
- Mie 级数负阶项：2D 展开是 n 从 -∞ 到 +∞，漏负阶项会得到错误方向图。
- Mie RCS 的绝对标度：σ=(4/k0)|f(φ)|²，注意 k0 与半径关系，曾因
  少乘半径 a 差 10 dB。
- 介质体阶梯边界：介质圆柱 RCS 对边界有效半径很敏感（-3 dB 误差），
  是 FDTD 处理介质体的已知难点；亚网格面积平均 εr 是标准改进手段。
- Drude ADE 的 J 项：E 更新中要减去电流项 dt/ε0·J，且 J 用半时间步
  Crank-Nicolson 递推（kp=(1-νΔt/2)/(1+νΔt/2)），否则等离子体层不稳定。
- 2D 主循环漏调 _update_jz()：simulate_cylinder_rcs 手动交错更新，
  漏掉 J 更新导致等离子体形同真空（RCS 低 30 dB）；补上后与 Mie 一致。
- 复参数贝塞尔级数的高阶阶乘乘积会溢出 float：改逐项递推
  （term_{k+1}=term_k·(-(z/2)²)/((k+1)(k+n+1))）。
- 高 fp 等离子体的倏逝场分辨率：fp=16 GHz 时鞘内趋肤深度约 3 mm，
  30 cells/λ 只有约 1.8 网格/δ → RCS 虚高到 450~900 dB；45 cells/λ
  （≥2.7 网格/δ）后稳定。经验规则：色散/倏逝介质至少 2~3 网格/δ。
- 碰撞频率单位：FDTD ADE 中 ν 按 rad/s，Hz 值必须乘 2π（fig34 曾
  直接传 Hz 导致与解析参考差 2π，审稿修复已统一）。
- 识别链路随机性：噪声必须使用传入的 rng，否则同种子也无法逐位
  复现（审稿修复：add_noise 已种子化）。

## 复试展示要点

- **一段话概括**：我用 Python 从零实现了 2D 时域有限差分电磁散射
  求解器，用 PEC 圆柱的 Mie 解析解验证了 RCS（中位误差 <0.7 dB），
  扩展等离子体鞘套与无人机微多普勒建模，并用仿真数据训练了
  纯 NumPy 目标识别网络（MLP，MC 92.7±1.9%）。
- **能讲清**：为什么用 FDTD（时域宽带、适合复杂色散介质/等离子体）、
  稳定性条件、CPML 原理、RCS 定义与误差来源、2D 单位边界。
- **有物理发现**：等离子体鞘套对 RCS 的影响是"三区非单调"的——
  透明区/截止吸收区（屏蔽）/反射主导区（增强），碰撞频率主导吸收；
  说明雷达频段与电子密度共同决定目标可探测性。
- **有机制结论**：透过鞘套识别退化由有效信噪比挤压决定（SNR 匹配
  对照 MC n=6 平均绝对差 0.012±0.004，逐点配对差披露见技术报告
  4.16）；HRRP（相位相干）对色散敏感、微多普勒（包络）稳健 →
  多特征融合与可靠性加权是自然方向。
- **可展示**：49 张成果图 + 代码仓库 + 验证数据缓存 + 技术报告骨架。

## 下一步路线

1. ✅ 参数扫描：电子密度/碰撞频率对鞘套目标 RCS 的影响（三区规律）。
2. ✅ 微多普勒：旋翼旋转对回波调制（三个验证点通过）。
3. ✅ AI 识别：叶片数分类基线（MLP MC 92.7±1.9%）；鲁棒性曲线
   （SNR=5 dB 94.7%）。
4. ✅ 创新方向 A：鞘套×旋翼复合回波 + 透过鞘套识别（双口径 + 匹配对照）。
5. ✅ 创新方向 C：时变鞘套×微多普勒（93.9~99.0% 稳健，MC n=6）。
6. ✅ 距离像域：HRRP 色散/假目标 + 识别退化（fp=9.5 中间点已补全）。
7. ✅ 识别率三维曲面：fp×ν×SNR 全工况图。
8. ✅ 时变鞘套×HRRP：已读范围内首验（fig33 已可复现）。
9. ✅ 全波验证：FDTD 共形壳包覆无人机（ν 单位已统一）。
10. ✅ 多特征融合：互补性成立，需可靠性加权（配对差支撑）。
11. ✅ Monte-Carlo 统计：全部带误差棒 + 95% CI + 种子可复现。
12. ✅ 网格分辨率研究：误差平台 0.4~0.9 dB。
13. ✅ 分层鞘套模型：TMM + 剖面族敏感性。
14. ✅ 分层修正实验：识别率曲线右移（MC）。
15. ✅ SNR 匹配对照：机制归因从相关性升级为对照支持（fig40）。
16. ✅ 3D 高频散射可行性原型：PEC 球 PO 面片 vs Mie（误差 1~2%，
    光学定理 1e-16），3D 路线成立（fig41）。
17. ✅ 阶段 5.1-5.4：3D 无人机网格 + PO RCS + 等离子体因子 +
    RCS 序列识别（fig42-44，退化模式与 2D 有效 SNR 机制一致，
    一致性推断）。
18. 🔲 成果整理：技术报告全文（绪论/方法/结果）+ 复试 PPT 定稿
（PPT 14 页已完成并通过视觉 QA，含独立全波交叉验证页）。

文献支撑见 `docs/论文要点与工程借鉴.md`（等离子体）与
`docs/论文要点与工程借鉴-微多普勒与识别.md`（微多普勒 + AI 识别 + RCS，共 36 篇）。
创新点查新清单见 `docs/创新方向调研.md`。
详细时间规划见 `docs/项目规划与复试准备.md`。
