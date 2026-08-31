"""Build current Chinese revision documents and a machine-readable claim map."""
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DOCS=ROOT/"docs"
CLAIMS: dict[str, dict[str, object]] = {}
def read(rel): return json.loads((ROOT/rel).read_text(encoding="utf-8"))
def at(d,path):
    for k in path: d=d[k]
    return d
def pair(key,source,mean_path,sd_path,scale=100,digits=1,suffix="%"):
    d=read(source)
    rendered=f"{scale*at(d,mean_path):.{digits}f}±{scale*at(d,sd_path):.{digits}f}{suffix}"
    CLAIMS[key]=dict(source=source,mean_path=mean_path,sd_path=sd_path,scale=scale,digits=digits,
                     suffix=suffix,rendered=rendered,source_sha256=hashlib.sha256((ROOT/source).read_bytes()).hexdigest())
    return rendered
def write(rel,text): (ROOT/rel).write_text(text.strip()+"\n",encoding="utf-8")
def main():
    current_manuscript = DOCS / "论文初稿-EMVision-2026-08-24.md"
    if current_manuscript.exists() and "初稿 v9" in current_manuscript.read_text(encoding="utf-8"):
        print("current v9 manuscript detected; legacy document builder skipped")
        return
    stats="data/recognition_stats.json";ctrl="data/protocol_controls.json"
    base=pair("blade_mlp",stats,["blade","mlp",0],["blade","mlp",1])
    soft=pair("blade_softmax",stats,["blade","softmax",0],["blade","softmax",1])
    s95=pair("sheath95",stats,["sheath","9.5",0],["sheath","9.5",1])
    s12=pair("sheath12",stats,["sheath","12.0",0],["sheath","12.0",1])
    noise=pair("noise_only",ctrl,["noise_only","mean"],["noise_only","sample_sd"])
    perm=pair("shuffled",ctrl,["shuffled_train_labels","mean"],["shuffled_train_labels","sample_sd"])
    c=read(ctrl);d=read("data/layered_recognition_stats.json")
    control_rows=[]
    for fp in c["fp_ghz"]:
        key=str(fp)
        vals=[pair(arm+key,ctrl,[arm,key,"mean"],[arm,key,"sample_sd"]) for arm in
              ("fixed_model","per_condition","without_absolute_envelope")]
        control_rows.append(f"| {fp:g} | "+" | ".join(vals)+" |")
    layer_rows=[]
    for fp in (9.5,12.,14.):
        i=d["fp_list"].index(fp);vals=[]
        for model in ("peak","rms","layered"):
            val=pair(model+str(fp),"data/layered_recognition_stats.json",["acc",model,i,0],["acc",model,i,1])
            vals.append(f'{d["atten"][model][i]:.1f} dB / {val}')
        layer_rows.append(f"| {fp:g} | "+" | ".join(vals)+" |")
    mad=pair("matched_mad","data/snr_matched_control.json",["mean_abs_diff"],["mean_abs_diff_std"],scale=1,digits=3,suffix="")
    po=read("data/drone3d_recognition.json")
    po_rows=[]
    for i,fp in enumerate(po["fp_ghz"]):
        val=pair("po"+str(fp),"data/drone3d_recognition.json",["accuracy_mean",i],["accuracy_std",i])
        po_rows.append(f"| {fp:g} | {val} |")
    h=read("data/hr_timevarying_results.json");t=read("data/time_varying_results.json")
    local=read("docs/validation/local_fdtd_sensitivity.json")
    local_rows=[]
    for row in local["rows"]:
        cfg=row["config"];v=row["rcs_dbm"]
        local_rows.append(f'| {cfg["name"]} | {cfg["cells_per_lambda"]} | {cfg["nsteps"]} | {cfg["contour_margin"]} | {v["deep_null"]:.2f} | {v["empty"]:.2f} | {row["shell_minus_same_outer_pec_db"]:.2f} |')
    p=DOCS/"论文初稿-EMVision-2026-08-24.md"
    old=p.read_text(encoding="utf-8")
    refs=old.split("## 参考文献",1)[1].strip()
    manuscript=f"""
# 等离子体层衰减模型下旋翼微多普勒识别的协议敏感性与数值验证

> 初稿 v6，2026-08-28 至 2026-08-29 修订。本文是数值实验稿，不是实测验证稿。
> 本版替代此前 v2–v5 的识别数值与机制表述。原稿和图件由 Git 基线 6e68f2d 保存。
> 目标期刊沿用《舰船电子工程》，作者、单位和部分参考文献字段仍待补充；未宣称已满足投稿要求。
> 当前图件为 paper_figures/rev_fig01–06；旧图 1–13 和旧答辩 PPT 不再用作本版证据。
> 本轮撤回 CST 单站外验结论、未收敛的深零点精度和“均匀层为普遍保守下界”表述。

**摘要：** 为区分介质衰减、接收噪声与训练协议对旋翼识别的影响，本文在假设的外置平面等离子体层中建立窄带旋翼回波数值模型，并以二维电磁计算和三维物理光学计算检查不同子模型的适用边界。固定接收噪声独立于当前样本和类别；均衡三分类的纯噪声与训练标签打乱对照分别为 {noise} 和 {perm}。在独立测试集上，等离子体频率为 9.5 GHz 时，各工况重训准确率为 {CLAIMS["per_condition9.5"]["rendered"]}，仅在无层条件训练的固定模型为 {CLAIMS["fixed_model9.5"]["rendered"]}。这一差异表明，条件内识别率不能代替跨工况泛化能力。恒定标量信道的信噪比匹配实验仅支持模型内数值一致性，不检验一般频率选择性色散。局部数值敏感性检查同时限制了深散射零点及微小材料差值的可信精度。研究结果适用于所给定的合成模型与噪声参考，尚不能外推为低空无人机天然鞘套场景或实际雷达性能。

**关键词：** 等离子体层；旋翼微多普勒；训练协议；负对照；数值验证

## 0 引言

旋翼微多普勒可提供叶片运动信息，相关回波建模与识别已有研究[4–6,17]；等离子体传播、包覆目标散射及距离像问题也有各自的研究背景[7–10,13,20]。把两类模型组合时，首先需要说明传播几何、信号任务和可观测量，而不能仅凭研究主题相近建立实际应用关系。

本文设置一个明确的数值问题：雷达与旋翼之间存在假设的外置平面等离子体层，发射与接收信号各穿越一次。本文不假设低速旋翼无人机因飞行自行形成再入等离子体鞘套，也不主张所选峰值参数对应已实现的装置。来源于再入研究的参数仅用于数值扫描；介质来源、维持方式和实验可实现性尚未建立。由此，本文不再以舰载低空防空“黑障”的直接应用作为已经成立的前提。

本研究关注三个可检验的问题：噪声是否携带目标标签信息；每工况重新训练与固定模型测试的结果有多大差异；近似计算及数值离散是否足以支持所报告的精度。静态模型将信道写成恒定复标量，其建模假设本身已经排除了边带之间的频率选择性变化，因而匹配信噪比实验的任务是检查实现与统计协议，不能独立证明普遍退化机制。相邻工作[15–19]用于说明对象和任务背景，不作为“首次提出”的证据。

## 1 方法

### 1.1 子模型及其关系

项目包含三个相互区分的计算分支。二维横磁时域有限差分（TMz FDTD）求解圆柱或目标截面的散射；旋翼解析回波与平板传递函数构成识别数据；三维物理光学（PO）计算静态目标的角度 RCS 序列。FDTD 的共形壳散射场没有直接输入旋翼分类器，三维静态角序列也不是旋翼微多普勒信号。因此，本文称其为相互检查的数值子模型，不称为运动目标全波散射到识别的统一端到端求解。

FDTD 采用 Yee 交错网格、卷积完全匹配层（CPML）、总场/散射场注入及近场至远场变换（NFFF），时间步为 Δt=0.99Δs/(c√2)。磁场半时间步相位在频域积分中补偿。基准测试使用圆柱 Mie 解；该基准的全角统计误差不能代替特定深零点的局部误差。二维散射宽度的对数量记为 dB·m，三维 RCS 记为 dBsm。共形圆柱示例的核半径为 0.05 m、外半径为 0.10 m，故层厚为 0.05 m；它与识别分支的 0.020 m 平板是不同模型。

### 1.2 等离子体传递与旋翼回波

采用 Drude 介电函数 εr(ω)=1−ωp²/(ω²+iωνc)。角频率入口为 ωp=2πfp、νc=2πfν；图表中的碰撞频率 GHz 数值表示 fν，不直接代入角频率公式。识别分支载频 f₀=10 GHz，fν=2.4 GHz，平板厚度 d=20 mm。静态基带观测为

y(t)=a·s(t)+n(t)，a=T(f₀)²，A=−10log₁₀|T(f₀)|⁴。 （1）

T 为单程复幅度传递系数。旋翼 s(t) 由叶片积分模型生成[4]，随机化转速、叶长、姿态、距离和初相；类别为 2、3、4 叶。采样率 200 kHz、观测时长 0.05 s。基准组载频在 10/24/35 GHz 中抽样；介质实验固定 10 GHz。模型幅度未与实际雷达方程或绝对接收瓦特标定，距离变化不能解释为已验证的探测距离性能。

分层实验使用 20 层预设剖面 fp,i=fp,peak·exp[−3.5((i+0.5)/20)²]（i=0…19），分别比较均匀峰值、均匀 RMS 和传输矩阵（TMM）三种表示。该剖面是参数化假设，不是实测流场。时变实验令 fp(t)=fp,0[1+0.5sin(2πfmod t)]，通过准静态传递函数调制回波；不将 1/fmod 直接称为经过验证的信道相干时间。

### 1.3 接收噪声、特征及划分

复噪声实部和虚部独立，其标准差为 σn=√[Pref/(2·10^(SNRref/10))]，其中 Pref=10⁻³ 为预先固定的模型幅度平方参考。它不从每条干净回波或类别计算。SNRref=10 dB 时总复噪声功率为 10⁻⁴；实际样本 SNR 仍随随机回波功率及介质衰减变化。“10 dB减去衰减”仅是参考 SNR，不能作为所有样本的实际 SNR。HRRP 使用独立固定参考幅度 0.5；两通道参考没有实测校准。

提取七维特征：包络闪烁频率、正频侧谱宽、包络均值、包络标准差、峰度、谱熵及直流能量占比。正频谱排除偶数长度 FFT 的负 Nyquist 点。MLP 使用单隐层 32 单元，学习率 0.08、批量 32；二维主实验训练 200 轮，三维角序列训练 150 轮。标准化参数只由训练集计算。

| 实验 | 样本与测试方式 | 模型训练 | 重复 |
|---|---|---|---|
| 叶片基准、静态/分层主扫描 | 每类250个，按类分层80/20 | 各条件独立训练 | 基准8次，主扫描6次 |
| 独立测试与特征消融 | 每类训练200个、测试50个；独立生成 | 各工况重训，或固定无层模型；另移除包络均值/SD | 6次 |
| 纯噪声负对照 | 同上，信号项设为0 | 在纯噪声训练/测试 | 6次 |
| 标签打乱负对照 | 无层训练标签随机置换，测试标签不改 | 置换后训练 | 6次 |
| 三维角序列 | 每类200个，分层80/20 | 每工况独立训练 | 6次 |
| HRRP峰计数 | 合成散射中心数分类 | 固定规则，不是MLP | 单次描述 |

独立对照训练种子为 0…5，测试种子为 1000…1005，标签置换种子为 2000…2005。固定模型在 fp=0 训练一次，其参数和标准化统计在后续测试中均不更新。各工况使用相同潜变量抽样规则，测试样本不参与训练。不同协议之间的数值差异不能被误读为重复计算误差。

### 1.4 统计与计算完整性

准确率报告运行间均值±样本 SD（ddof=1）。均值区间采用 Student-t：mean±t₀.₉₇₅,n−1·SD/√n，n=6 和 8 对应临界值约 2.571 和 2.365。其正态近似条件并未由小样本充分验证；区间只描述合成随机种子变化，不包含流场、几何、数值离散和真实设备的不确定性。全正确样本产生零运行 SD，不表示未知总体不存在风险。配对比较保留逐种子差；未实施预设界值的等价性检验，也未据此作多个显著性发现。

PO 在三角面片上使用 n² 个等面积子三角形质心，权重总和为面片面积 A。修订前子分分支错误覆盖平行四边形并仅累加 A/2，正入射产生约 −6.02 dB 偏差，斜入射相位亦错误。因此本版重算相关模板，不能给旧曲线统一加 6 dB。测试覆盖 n=1/2/8/32 的平板解析锚点、斜入射孔径积分及顶点顺序不变性。

## 2 验证范围

代数与退化极限测试检查贝塞尔函数、Mie 解、单层/分层传递、真空极限、时变静态极限及特征管道。统一入口 scripts/run_tests.py 枚举全部 test_ 函数，结果保存于 docs/validation/test_results.json，不依赖旧文件内可能漏项的主程序。识别率的有利排序不作为单元测试公理；该排序必须由实验结果判断。

CST 原生导出保留作待核验资料。本轮检查发现，提取脚本在同一 [pw] 远场树上扫描观察方位；现有导出未保留每个偏航角的入射波、接收方向及成功求解对应关系，平移观察角不能确立单站偏航序列。旧三维接入还存在缩比 STL 与全尺寸 PO 混比问题。因此撤回旧多频/极化误差表及识别“全波外验”；入口在观测来源不合格时停止。恢复该验证须取得同 STL、同频率且接收方向等于入射传播方向反向的逐角记录。openEMS 历史基准也不等同于本轮识别外验。

## 3 结果与讨论

### 3.1 负对照与训练协议敏感性（图1）

纯噪声准确率为 {noise}，其运行均值 95% 区间为 {100*c["noise_only"]["ci95"][0]:.1f}%–{100*c["noise_only"]["ci95"][1]:.1f}%；训练标签打乱为 {perm}。均衡三分类机会水平为 33.33%。这些负对照未显示旧噪声尺度通道中的高分类能力，但它们不是对所有潜在数据泄漏的证明。

独立测试集结果如下。fp=9.5 GHz 时，固定模型与重训模型相差明显，表明主扫描的高识别率依赖工况适配。移除绝对包络均值与标准差后，中低衰减工况的重训模型仍可分类；该消融不能证明其余特征在所有信道下不失真。

| fp (GHz) | 固定无层模型 | 各工况重训 | 去除包络均值/SD后重训 |
|---|---|---|---|
{chr(10).join(control_rows)}

基准叶片分类中，Softmax 为 {soft}，MLP 为 {base}（n=8）。主扫描采用分层随机留出，在 fp=9.5/12 GHz 下分别为 {s95}/{s12}（n=6）；它与上表独立生成测试集不是同一划分协议。本文不再将旧版约52%的结果称为三分类随机水平。

### 3.2 剖面假设改变数值结果，但不构成性能界（图2）

| fp (GHz) | 均匀峰值：衰减/准确率 | 均匀 RMS：衰减/准确率 | 假设分层 TMM：衰减/准确率 |
|---|---|---|---|
{chr(10).join(layer_rows)}

结果说明所选剖面对模型输出影响显著。均匀峰值是本组指定参数中的对照之一，未证明它对所有厚度、剖面、入射角或频率均给出最大衰减；准确率也未证明单调。因此不将其称为“最不利工况”或“保守下界”，不把分层/RMS 称为“真实口径”。

### 3.3 SNR匹配只检查恒定标量模型（图3）

对于 a≠0，式（1）除以 a 后得到 s+n/a；在圆对称复高斯噪声下，n/a 的分布由噪声尺度及 |a| 决定。这一模型关系使匹配噪声对照具有预期的一致性。六次运行的各频点平均绝对准确率差为 {mad}（准确率单位），逐点配对区间见图3及原始 JSON。

该结果检查的是给定模型、特征标准化和有限样本训练是否相容。由于 T 仅在 f₀ 处取值，模型没有检验 T(f₀+fD) 在微多普勒边带上的变化，不能据此排除一般色散造成的失真；区间覆盖零也不证明两协议等价。

### 3.4 时变与HRRP结果只作任务内描述（图4）

时变微多普勒重训准确率范围为 {100*min(t["accs"]):.1f}%–{100*max(t["accs"]):.1f}%（六次均值）；在另一个散射中心数任务中，HRRP 单次峰计数准确率从静态 {100*h["acc_hrrp_peak_count"][0]:.1f}% 变为 5 kHz 时 {100*h["acc_hrrp_peak_count"][-1]:.1f}%。单散射点距离像的 PSLR 从 {h["pslr_db"][0]:.1f} dB 变为 {h["pslr_db"][-1]:.1f} dB。两任务的噪声参考、分类器和观测方式不同，不能把数值差直接解释为微多普勒优于 HRRP 的公平比较，也不能把准静态调制结果直接当作实测非平稳等离子体效应。

### 3.5 三维PO角序列是独立的合成任务（图5）

| fp (GHz) | 固定 −40 dBsm 等效噪声地板准确率（n=6） |
|---|---|
{chr(10).join(po_rows)}

三类分别为四旋翼网格、固定翼网格和球；观测是静态目标偏航 RCS 向量。修正 PO 后，fp=14 GHz 仍高于机会水平，不应沿用旧版“高fp均降至随机”的说法。地板扫描显示输出对绝对幅度与噪声设定敏感。该实验没有独立全波或实测分类验证，也不能替代叶片数识别。共形壳总散射增强与内部旋翼信息是否能穿透是不同可观测问题，本文不再用前者证明后者得到保留。

### 3.6 深零点与微小差值尚未数值收敛（图6）

在 6 GHz、核半径5 cm、外半径10 cm的局部检查中，深零点取 fp=4 GHz、fν=8 GHz；小差值对照取 fp=9.5 GHz、fν=2.4 GHz 的壳目标减去同外半径 PEC。下表中的轮廓间距以网格数计。

| 配置 | cell/λ | 时间步数 | 轮廓间距 | 深零点(dB·m) | 空场(dB·m) | 壳−同外半径PEC(dB) |
|---|---|---|---|---|---|---|
{chr(10).join(local_rows)}

原配置的深零点低于空场残留，延时、网格和积分轮廓改变后又明显移动；小差值同样不稳定。由此撤回“最深抑制18.8 dB已确定”和“−0.38 dB净效应很小已得到证明”的定量主张。不同尺寸的 PEC 比较仍可作为几何对照设计，但不能将几个未收敛值的相减解释为可靠的物理效应分解。现有局部检查不构成严格误差界，完整数值误差控制仍待完善。

## 4 结论

本文通过修正三角面片积分、固定独立接收噪声并加入负对照，重新建立了可追溯的旋翼识别数值实验。当前最明确的结果是训练协议敏感性：同一介质工况下，条件内重训性能与固定无层模型性能可以显著不同，必须分开报告。恒定标量的匹配实验仅是模型内一致性检查；分层结果依赖假设剖面；三维角序列与微多普勒是不同任务。

本研究仍缺少具有明确物理来源的介质场景、频率选择性动态信道验证、合格的 CST 单站逐角数据以及实测回波。局部 FDTD 误差也未达到支持深零点和小差值精确归因的程度。上述边界限制当前论文的结论强度，不能用更多识别小数位或通过单元测试代替物理证据。

## 图注

图1 独立测试与负对照。每类训练200、测试50个样本；n=6个合成种子。左图误差棒为样本SD，右图为运行均值95% Student-t区间；固定模型只在无层条件训练。

图2 三种假设剖面的衰减与叶片分类。每类250样本、分层80/20留出、各工况重训、n=6，误差棒为样本SD，不代表物理模型不确定性。

图3 恒定标量信道的SNR匹配一致性。左图均值±样本SD；右图六次运行的配对均值差及95% Student-t区间。不进行等价性判断。

图4 不同任务的时变结果。微多普勒为六次MLP重训，HRRP为单次峰计数，PSLR为单散射点模型；不作为跨任务公平性能比较。

图5 修正PO三维角序列与噪声地板扫描。全部模板由PO生成，每工况独立重训，n=6，误差棒为样本SD；无CST外验。

图6 局部FDTD敏感性。展示时长、网格及轮廓改变后的深零点、空场残留和小差值；不把这些离散数值解释为已收敛的物理极限。

## 参考文献

{refs}
"""
    write("docs/论文初稿-EMVision-2026-08-24.md",manuscript)
    summary=f"""
# 本轮修订结果与证据（2026-08-28/29）

## 当前结论

- 纯噪声负对照：{noise}；训练标签打乱：{perm}。三类均衡机会水平为33.33%。
- fp=9.5 GHz独立测试：各工况重训 {CLAIMS["per_condition9.5"]["rendered"]}，固定无层模型 {CLAIMS["fixed_model9.5"]["rendered"]}。
- 主扫描fp=12 GHz：{s12}。旧逐样本噪声协议下的约52%不能继续引用。
- 三维PO fp=14 GHz：{CLAIMS["po14.0"]["rendered"]}；其任务与噪声地板均不同于二维叶片分类。
- CST单站外验撤回；局部FDTD深零点和微小净差撤回精确物理解读。代码、原生导出和历史版本保留。

## 逐项处理

| 问题 | 处理与证据 | 状态 |
|---|---|---|
| PO积分域与半面积权重 | src/po3d.py；正/斜入射平板测试；三维结果已重算 | 已修正 |
| 标签相关噪声 | 固定Pref=1e-3、HRRP参考幅度0.5；纯噪声/置换对照 | 已修正 |
| 全局随机却写分层 | train_test_split按类划分；独立测试另列 | 已修正 |
| SD和CI定义错误 | ddof=1、Student-t、逐种子数据 | 已修正 |
| SNR标注 | 参考SNR与实际样本SNR分开 | 已修正 |
| 只重训却声称泛化 | 加固定无层模型，冻结训练标准化 | 已补测 |
| “标量色散不破坏特征” | 改为恒定标量模型内一致性；无一般色散结论 | 已收窄 |
| 真实/最不利/保守下界 | 改为三个预设剖面；无普遍界证明 | 已撤回 |
| 低空旋翼天然鞘套 | 明确外置假设平板；物理装置来源待建立 | 已标明边界 |
| CST尺寸、频率、观察角错配 | 原始导出不证明单站偏航；阻止旧入口重发结论 | 已撤回，实验待重建 |
| 深零点与-0.38dB精度 | 四配置局部时长/网格/轮廓/空场审计 | 精确主张已撤回 |
| 半径/厚度混淆 | 5cm核半径、10cm外半径、5cm厚度 | 已修正 |
| 旧测试只覆盖部分函数 | 统一发现运行全部test_；性能排序改为实验结果 | 已修正 |
| 旧曲面缓存复用 | 协议版本门控；旧缓存不再接受 | 已修正 |

## 模型与术语约定

| 术语 | 本版定义 |
|---|---|
| 外置平面等离子体层 | 识别分支的假设传播介质，不是低速目标天然鞘套 |
| 共形壳 | FDTD散射分支，不能从总RCS推出内部运动信息 |
| 参考SNR | 相对固定模型参考功率；非实测接收SNR |
| 样本SD | 随机种子运行间SD，ddof=1 |
| 固定模型 | 仅fp=0训练；参数与标准化统计均冻结 |
| 条件内重训 | 每个测试条件使用该条件训练集；不是部署泛化 |
| CST原生观察角数据 | 保留原值；尚不足以建立单站逐角验证 |

## 复现与验证

使用带NumPy和matplotlib的Python环境：
- python -B scripts/run_tests.py
- python -B scripts/recompute_revision.py
- python -B scripts/revision_local_fdtd.py
- python -B scripts/build_revision_figures.py
- python -B scripts/build_revision_documents.py
- python -B tests/verify_claims.py

每项重算在 docs/validation/revision_20260828 留下日志、运行原始汇总和源码哈希。
新对照原始准确率、配对数据、模型设置保留于对应JSON。
本轮实际运行环境为Python 3.11及NumPy 2.4.6、matplotlib 3.11.1；不保证不同数值库逐位一致。
完整测试结果见 docs/validation/test_results.json；图件清单见 paper_figures/revision_manifest.json。
数值差异与负对照改变如实保留，没有为保持旧结论调整参数。

## 尚未完成的科研验证

这是修复及结论降级，不是已完成投稿验证。仍需：确定真实实验场景；构建频率选择性/动态传播对照；
重建同几何同频率CST单站逐角观测；完善FDTD局部收敛；补实测数据；核实参考文献缺失字段。
没有执行新的CST/openEMS求解，也没有把历史PPT更新为本版。

## Git与历史资料

每个修复阶段形成独立本地提交。远程 origin 为 https://github.com/feiranzhao15077/EMvision.git 的 master。
本轮推送被安全检查要求明确目的地授权，确认前不声称已上传。旧版代码、缓存与文档可从基线6e68f2d追溯。
"""
    write("docs/修订结果-2026-08-28.md",summary)
    metrics="\n".join(f'| {k} | {v["rendered"]} | {v["source"]} |' for k,v in CLAIMS.items())
    write("docs/证据链核对表.md",f"""# 当前证据链核对表

本版仅引用修订后数据；历史97项固定数字核验不能证明当前模型正确。
机器可读映射见 validation/revision_claims.json，验证入口为 tests/verify_claims.py。

| 指标 | 当前值（均值±样本SD） | 原始来源 |
|---|---|---|
{metrics}

当前主张和限制见 [修订结果](修订结果-2026-08-28.md)。CST外验和未收敛精确物理量不列为通过项。
""")
    write("docs/技术报告/技术报告-EMVision.md",f"""# EMVision 技术报告：修订版

> 2026-08-28/29。本文件替代此前约90KB报告中的失效结果与强结论。
> 完整历史推导和实验过程仍可通过Git基线6e68f2d读取；不删除源码、原生数据或历史审稿记录。

## 模块与边界

| 模块 | 作用 | 当前验证范围 |
|---|---|---|
| fdtd2d / fdtd_plasma | 二维散射与Drude材料 | 解析基准及局部敏感性；深零点精度不足 |
| micro_doppler / recognition_data | 旋翼回波与七维特征 | 理论量、独立噪声、分层划分、负对照 |
| sheath_microdoppler / layered_plasma | 假设平板和分层传递 | 恒定标量/准静态模型，不等同动态全波 |
| po3d / target3d | 三维静态角序列 | 已修正积分并重算；无合格CST单站外验 |
| recognition | NumPy分类器 | 条件内与固定模型分开报告 |

## 当前主要结果

基准MLP {base}；静态主扫描fp=9.5/12GHz为{s95}/{s12}。
独立测试fp=9.5GHz的条件重训与固定模型为{CLAIMS["per_condition9.5"]["rendered"]}/{CLAIMS["fixed_model9.5"]["rendered"]}。
纯噪声{noise}。上述均为合成实验，不是设备性能。

## 方法、完整表格和复现

正文方法与结果见 [修订论文](../论文初稿-EMVision-2026-08-24.md)；
问题处理见 [修订结果](../修订结果-2026-08-28.md)；
机器核对表见 [证据链](../证据链核对表.md)；
原始运行在 docs/validation/revision_20260828。

拒绝用旧“最深18.8dB抑制”“−0.38dB净效应”“CST全波稳健外验”作当前结论。
共形壳总散射与内部运动可见性不同；不可互相替代。参数剖面和噪声地板未实测标定。
""")
    write("README.md",f"""# EMVision / 电磁慧眼

二维电磁仿真、旋翼微多普勒和三维PO角序列的可复现数值项目。当前为**假设介质条件下的合成研究**，没有实测识别验证。

## 2026-08-28/29 修订

已修正三角面片PO积分、标签相关噪声、分层划分及运行统计，并重算相关实验。
纯噪声负对照 {noise}；fp=9.5GHz独立测试的条件重训/固定模型为
{CLAIMS["per_condition9.5"]["rendered"]}/{CLAIMS["fixed_model9.5"]["rendered"]}。高条件内准确率不能代替跨工况泛化。

CST单站外验和未收敛的深零点/微小净差结论已撤回。旧论文图、报告结论和PPT不能作为本版证据。

## 当前入口

- [论文初稿 v6](docs/论文初稿-EMVision-2026-08-24.md)
- [逐项修订与未完成的科研验证](docs/修订结果-2026-08-28.md)
- [技术报告](docs/技术报告/技术报告-EMVision.md)
- [证据链核对表](docs/证据链核对表.md)
- [当前论文图件](paper_figures/manifest.md)
- [测试记录](docs/validation/test_results.json)

## 运行

依赖见 requirements.txt。运行 python -B scripts/run_tests.py 执行全部测试；
python -B scripts/recompute_revision.py 重算本轮实验；
python -B scripts/revision_local_fdtd.py 补算局部数值敏感性；
python -B scripts/build_revision_figures.py 和 scripts/build_revision_documents.py 更新图文；
python -B tests/verify_claims.py 核对当前产物与来源。

CST旧入口只做证据审计；识别入口拒绝未经核验的观察角扫描。没有自动运行商业求解器。
每个结果的日志、种子数据和源码哈希位于 docs/validation/revision_20260828。
历史内容由Git基线6e68f2d保留；D盘是工作目录，不要把根目录所有文件加入Git。
""")
    write("docs/复试答辩问答清单.md",f"""# 修订后答辩问答

1. 项目已证明什么？固定噪声协议下的合成识别结果，以及训练方式对结果的影响。
2. 纯噪声能分类吗？本轮六次结果{noise}，三类机会水平33.33%；不能用此前约52%解释有效信号。
3. 96%左右意味着部署稳健吗？不意味着。独立测试fp=9.5GHz重训{CLAIMS["per_condition9.5"]["rendered"]}，固定模型{CLAIMS["fixed_model9.5"]["rendered"]}。
4. 匹配SNR证明一般色散机理吗？不证明。模型从定义上只有恒定复标量。
5. 分层是实际流场吗？不是，是20层参数化剖面；均匀峰值也未证明是普遍最不利界。
6. 低空无人机为何有再入鞘套？本项目没有证明这种物理场景；识别模型改为假设外置平板介质。
7. CST完成外验了吗？没有。原生观察角导出尚不能确立单站偏航关系，旧外验已撤回。
8. 共形壳散射强是否意味着旋翼可见？不是同一可观测量，不能互推。
9. −0.38dB和深零点可靠吗？局部敏感性不足以支撑精确归因，已撤回该强结论。
10. 每次误差棒表示什么？随机种子运行间样本SD；t区间不包含物理与数值模型误差。
11. 代码验证如何复现？运行scripts/run_tests.py及tests/verify_claims.py，查看JSON报告。
12. 下一步最关键是什么？明确物理可实现场景、合格的单站全波数据与实测回波，再讨论投稿强结论。

完整数值见 [证据链](证据链核对表.md)，不沿用旧问答中的头条数值。
""")
    outline="""# 论文当前结构

1. 定义假设外置平面介质，不混同低空无人机和再入体。
2. 说明三个子模型、固定噪声与两类训练协议。
3. 以纯噪声和标签置换建立负对照，报告固定模型的域偏移。
4. 将分层、匹配SNR和时变结果放在各自假设范围内。
5. 将三维静态角序列与微多普勒区分，披露撤回的CST外验。
6. 以局部FDTD审计限制精度，明确未完成的科研验证。

当前全文见 [修订论文](论文初稿-EMVision-2026-08-24.md)，数据见修订结果与证据链。
"""
    write("docs/论文大纲-EMVision-2026-08-24.md",outline)
    for p in (ROOT/"paper_rewriting_output").glob("*.md"):
        p.write_text("# 写作资料状态：本轮修订已替代旧论证\n\n当前论证、数值与边界统一以 [修订结果](../docs/修订结果-2026-08-28.md) 和 [论文v6](../docs/论文初稿-EMVision-2026-08-24.md) 为准。\n\n本文件此前的首次性、机制归因、真实/保守下界或CST外验表述不再使用；旧内容可从Git基线6e68f2d追溯。\n",encoding="utf-8")
    write("docs/validation/revision_claims.json",json.dumps(dict(claims=CLAIMS,
        note="Rendered pairs must be recomputed from source paths; no favorable performance thresholds."),ensure_ascii=False,indent=2))
    print("updated manuscript, report, README, evidence and writing notes;",len(CLAIMS),"traceable metric pairs")
if __name__=="__main__": main()
