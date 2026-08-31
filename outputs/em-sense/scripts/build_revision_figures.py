"""Build the revised paper figures from audited cached results (no model rerun)."""
import csv
import hashlib
import json
import os
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault("MPLCONFIGDIR",str(ROOT/".mplcache"))
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.sans-serif":["Microsoft YaHei","SimHei"],"font.size":9,
 "axes.unicode_minus":False,"svg.fonttype":"none","pdf.fonttype":42})
OUT=ROOT/"paper_figures"
OUT.mkdir(exist_ok=True)
def load(name):
    return json.loads((ROOT/"data"/name).read_text(encoding="utf-8"))
def curve(ax,x,m,s,label,fmt="o-",color=None):
    ax.errorbar(x,100*np.array(m),yerr=100*np.array(s),fmt=fmt,capsize=3,label=label,color=color)
def accuracy_axis(ax):
    ax.axhline(100/3,color="black",ls=":",lw=1,label="三类均衡机会水平")
    ax.set(xlabel="等离子体频率 fp (GHz)",ylabel="识别率 (%)",ylim=(0,105))
    ax.grid(alpha=.2)
ENTRIES: list[dict[str, object]] = []
def save(fig,name,sources,caption):
    fig.tight_layout()
    fig.savefig(OUT/(name+".png"),dpi=300,bbox_inches="tight")
    fig.savefig(OUT/(name+".svg"),bbox_inches="tight")
    svg_path = OUT/(name+".svg")
    svg_path.write_text("\n".join(line.rstrip() for line in svg_path.read_text(encoding="utf-8").splitlines())+"\n", encoding="utf-8")
    fig.savefig(OUT/(name+".pdf"),bbox_inches="tight")
    plt.close(fig)
    ENTRIES.append(dict(name=name,sources=sources,caption=caption,
        source_sha256={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in sources}))
def main():
    c=load("protocol_controls.json")
    fig,axes=plt.subplots(1,2,figsize=(10,4.3),gridspec_kw={"width_ratios":[2,1]})
    for key,label,fmt in (("per_condition","各工况重训","o-"),("fixed_model","固定无层模型","s--"),
                          ("without_absolute_envelope","移除包络均值/SD后重训","^:")):
        vals=[c[key][str(fp)] for fp in c["fp_ghz"]]
        curve(axes[0],c["fp_ghz"],[v["mean"] for v in vals],[v["sample_sd"] for v in vals],label,fmt)
    accuracy_axis(axes[0]);axes[0].legend(fontsize=8);axes[0].set_title("(a) 独立测试集：均值 ± 样本 SD，n=6")
    vals=[c[k] for k in ("noise_only","shuffled_train_labels")]
    mean=np.array([v["mean"] for v in vals])*100
    ci=np.array([v["ci95"] for v in vals])*100
    axes[1].errorbar([0,1],mean,yerr=np.array([mean-ci[:,0],ci[:,1]-mean]),fmt="o",capsize=5,color="#0072B2")
    axes[1].axhline(100/3,color="black",ls=":")
    axes[1].set(xticks=[0,1],xticklabels=["纯噪声","训练标签打乱"],ylim=(0,105),ylabel="识别率 (%)",title="(b) 负对照：均值及 95% t 区间")
    save(fig,"rev_fig01_controls",["data/protocol_controls.json"],"独立生成训练/测试样本，每类200/50个；六次种子重复。左为样本SD，右为运行均值95% Student-t区间，无等价性检验。")
    d=load("layered_recognition_stats.json")
    fig,axes=plt.subplots(1,2,figsize=(10,4.3))
    for key,label,fmt in (("peak","均匀峰值","o-"),("rms","均匀 RMS","s--"),("layered","假设分层 TMM","^:")):
        axes[0].plot(d["fp_list"],d["atten"][key],fmt,label=label)
        a=np.array(d["acc"][key]);curve(axes[1],d["fp_list"],a[:,0],a[:,1],label,fmt)
    axes[0].set(xlabel="等离子体频率 fp (GHz)",ylabel="往返衰减 (dB)",title="(a) 三种预设剖面")
    axes[0].grid(alpha=.2);axes[0].legend(fontsize=8)
    accuracy_axis(axes[1]);axes[1].set_title("(b) 各工况重训：均值 ± 样本 SD，n=6")
    save(fig,"rev_fig02_layered",["data/layered_recognition_stats.json"],"20 mm层，10 GHz载频，20层假设剖面；每类250个样本，分层80/20划分，六次重复。曲线不构成普遍性能上下界。")
    d=load("snr_matched_control.json")
    fig,axes=plt.subplots(1,2,figsize=(10,4.3))
    curve(axes[0],d["fp_ghz"],d["acc_sheath"],d["acc_sheath_std"],"恒定标量层","o-")
    curve(axes[0],d["fp_ghz"],d["acc_matched_clean"],d["acc_matched_clean_std"],"无层匹配噪声","s--")
    accuracy_axis(axes[0]);axes[0].legend(fontsize=8);axes[0].set_title("(a) 各工况重训，均值 ± 样本 SD")
    m=100*np.array(d["pairwise_diff_mean"]);ci=100*np.array(d["pairwise_diff_ci95"])
    axes[1].errorbar(d["fp_ghz"],m,yerr=np.array([m-ci[:,0],ci[:,1]-m]),fmt="o",capsize=4)
    axes[1].axhline(0,color="black",ls=":")
    axes[1].set(xlabel="等离子体频率 fp (GHz)",ylabel="配对准确率差 (百分点)",title="(b) 运行配对差及 95% t 区间，n=6")
    axes[1].grid(alpha=.2)
    save(fig,"rev_fig03_matched",["data/snr_matched_control.json"],"恒定标量模型的一致性检查。区间覆盖零不证明等价；本实验未引入边带频率选择性色散。")
    d=load("time_varying_results.json");h=load("hr_timevarying_results.json")
    fig,axes=plt.subplots(1,2,figsize=(10,4.3))
    curve(axes[0],d["f_mods"],d["accs"],d["accs_std"],"微多普勒 MLP（6次）","o-")
    axes[0].plot(h["f_mods"],100*np.array(h["acc_hrrp_peak_count"]),"s--",label="HRRP峰计数（单次）")
    axes[0].axhline(100/3,color="black",ls=":")
    axes[0].set(xlabel="调制频率 (Hz)",ylabel="识别率 (%)",ylim=(0,105),title="(a) 不同任务/噪声参考，仅作描述")
    axes[0].legend(fontsize=8);axes[0].grid(alpha=.2)
    axes[1].plot(h["f_mods"],h["pslr_db"],"o-",color="#0072B2")
    axes[1].set(xlabel="调制频率 (Hz)",ylabel="PSLR (dB)",title="(b) 单散射点距离像旁瓣指标")
    axes[1].grid(alpha=.2)
    save(fig,"rev_fig04_time",["data/time_varying_results.json","data/hr_timevarying_results.json"],"左侧微多普勒为六次样本SD，HRRP为单次峰值计数。两任务、SNR参考、分类器不同，不作优劣的统计推断。")
    d=load("drone3d_recognition.json");floor=load("drone3d_floor_sensitivity.json")
    fig,axes=plt.subplots(1,2,figsize=(10,4.3))
    for key,vals in d["clean_sequences_db"].items():
        axes[0].plot(d["yaw_deg"],vals,label=key)
    axes[0].set(xlabel="目标偏航角 (deg)",ylabel="PO RCS (dBsm)",title="(a) 修正积分后的三类 PO 模板")
    axes[0].legend(fontsize=8);axes[0].grid(alpha=.2)
    markers=["o-","s--","^:","D-.","v-"]
    for (key,v),fmt in zip(floor["accuracy"].items(),markers):
        curve(axes[1],d["fp_ghz"],v["accuracy_mean"],v["accuracy_std"],key+" dBsm",fmt)
    accuracy_axis(axes[1]);axes[1].set_title("(b) 各工况重训，固定等效 RCS 噪声地板")
    axes[1].legend(fontsize=7)
    save(fig,"rev_fig05_po3d",["data/drone3d_recognition.json","data/drone3d_floor_sensitivity.json"],"静态RCS角序列分类，不是旋翼微多普勒识别；全为PO合成，六次样本SD。固定地板取值是仿真假设，不是实测雷达灵敏度。")
    path="docs/validation/local_fdtd_sensitivity.json"
    d=json.loads((ROOT/path).read_text(encoding="utf-8"));rows=d["rows"]
    fig,axes=plt.subplots(1,2,figsize=(10,4.3));x=np.arange(len(rows))
    for key,label,fmt in (("deep_null","旧深零点工况","o-"),("empty","匹配空场残留","s--")):
        axes[0].plot(x,[v["rcs_dbm"][key] for v in rows],fmt,label=label)
    axes[0].set(ylabel="2D RCS (dB·m)",title="(a) 深零点对数值配置敏感")
    axes[0].legend(fontsize=8)
    axes[1].plot(x,[v["shell_minus_same_outer_pec_db"] for v in rows],"o-")
    axes[1].set(ylabel="壳目标 − 同外半径 PEC (dB)",title="(b) 小差值未获精度支持")
    labels=["原配置","延长时长","细网格+长时长","改变积分轮廓"]
    for ax in axes:
        ax.set(xticks=x,xticklabels=labels);ax.tick_params(axis="x",labelrotation=20);ax.grid(alpha=.2)
    save(fig,"rev_fig06_fdtd",[path],"局部敏感性而非严格误差界；核半径5 cm、外半径10 cm、厚度5 cm。旧深零点与微小净效应不作为已收敛物理量。")
    manifest=dict(status="current_revision_figures_only",dpi=300,backend="Python/matplotlib",
        data_kind="synthetic numerical experiments; no measured samples",figures=ENTRIES)
    (OUT/"revision_manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    lines=["# 当前论文图件（2026-08-28 修订）","","仅 rev_fig01–06 为当前稿件图。原 fig01–13 保留作历史资产，不能作为本轮有效结果。","",
           "| 图号 | 文件 | 数据与统计 |","|---|---|---|"]
    for i,e in enumerate(ENTRIES,1): lines.append(f'| {i} | [{e["name"]}.png]({e["name"]}.png) | {e["caption"]} |')
    (OUT/"manifest.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    print("built",len(ENTRIES),"audited figure sets")
if __name__=="__main__": main()
