"""Render seven compact, reproducible submission figures from frozen artifacts."""
from pathlib import Path
import shutil
import json
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/figures/submission"
OUT.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.family":"sans-serif", "font.sans-serif":["SimSun","Microsoft YaHei","DejaVu Sans"], "font.size":9, "axes.titlesize":10,
                    "axes.unicode_minus":False,
                     "axes.labelsize":9, "legend.fontsize":8, "figure.dpi":150, "savefig.dpi":450,
                     "axes.spines.top":False, "axes.spines.right":False})

def save(fig, name):
    fig.savefig(OUT / f"{name}.png", bbox_inches="tight", facecolor="white")
    fig.savefig(OUT / f"{name}.pdf", bbox_inches="tight", facecolor="white")
    plt.close(fig)

d = json.loads((ROOT / "data/factorial_attribution_n20/results.json").read_text(encoding="utf-8"))["aggregate"]
corners = ["v000","v100","v010","v110","v001","v101","v011","v111"]
means = [d["corners"][x]["mean"] for x in corners]
ci = [d["corners"][x]["bootstrap_ci95"] for x in corners]

# F1 protocol schematic
fig, ax = plt.subplots(figsize=(7.2,3.0)); ax.axis("off"); ax.set_xlim(0,10); ax.set_ylim(0,4)
for x, title, body, color in [(0.3,"Training domain","C / G / P\n2×2×2 paired corners","#0072B2"),(4.0,"Fixed test domain","sparse generator\nf0=10 GHz; fp=9.5 GHz\njoint holdout","#009E73"),(7.6,"Audit outputs","paths • interactions\nMacro-F1","#D55E00")]:
    ax.add_patch(FancyBboxPatch((x,.9),2.1,2.1,boxstyle="round,pad=.08",fc=color,alpha=.15,ec=color,lw=2)); ax.text(x+1.05,2.35,title,ha="center",weight="bold"); ax.text(x+1.05,1.55,body,ha="center",va="center")
for x in (2.4,6.1): ax.add_patch(FancyArrowPatch((x,.0+1.95),(x+1.45,1.95),arrowstyle="->",mutation_scale=16,lw=1.8,color="#444"))
ax.text(5,3.55,"Strictly paired latent variables, noise and sample order",ha="center",weight="bold")
save(fig,"submission_F1_protocol")
# The final Figure 1 is author-supplied artwork; preserve it byte-for-byte
# while keeping the remaining figures reproducibly rendered below.
user_f1 = ROOT / "docs/figures/source/figure1_user.png"
if user_f1.exists():
    shutil.copyfile(user_f1, OUT / "submission_F1_protocol.png")
    from PIL import Image
    with Image.open(user_f1) as im:
        im.convert("RGB").save(OUT / "submission_F1_protocol.pdf", "PDF", resolution=300.0)

# F2 protocol sensitivity and negative controls
controls=json.loads((ROOT/"data/protocol_controls.json").read_text(encoding="utf-8"))
fig, ax = plt.subplots(figsize=(6.6,3.6)); fpx=np.array(controls["fp_ghz"])
for key,color,label in [("fixed_model","#0072B2","固定模型"),("per_condition","#009E73","按工况重训"),("without_absolute_envelope","#E69F00","去除包络均值/标准差")]:
    v=controls[key]; y=np.array([v[str(f)]["mean"] for f in fpx]); sd=np.array([v[str(f)]["sample_sd"] for f in fpx]); ax.errorbar(fpx,y,yerr=sd,marker="o",markersize=4,capsize=3,lw=1.5,color=color,label=label)
ax.axhline(1/3,color="#555",ls="--",lw=1,label="随机猜测"); ax.set_xlabel("等离子体频率 fp (GHz)"); ax.set_ylabel("准确率"); ax.set_title("协议敏感性与负对照"); ax.legend(frameon=False,ncol=2,loc="upper center",bbox_to_anchor=(0.5,-0.16)); fig.subplots_adjust(bottom=0.25); save(fig,"submission_F2_protocol_sensitivity")

# F3 n=20 corners
fig, ax = plt.subplots(figsize=(6.8,3.8)); x=np.arange(8); ci_arr=np.array(ci); yerr=np.vstack([np.array(means)-ci_arr[:,0],ci_arr[:,1]-np.array(means)]); ax.errorbar(x,means,yerr=yerr,fmt="o",ms=5,capsize=3,lw=1.3,color="#0072B2"); ax.plot(x,means,color="#0072B2",alpha=.35,lw=1); ax.axhline(1/3,color="#555",ls="--",lw=1,label="随机猜测"); ax.set_xticks(x,corners); ax.set_xlabel("C/G/P 角点"); ax.set_ylabel("宏平均 F1"); ax.set_ylim(0,1.08); ax.set_title("n=20 八角点性能"); ax.legend(frameon=False); save(fig,"submission_F3_corners")

# F4 path marginals
paths=d["paths"]; labels=list(paths); factors=["C","G","P"]; fig,ax=plt.subplots(figsize=(7,3.8)); w=.24; xp=np.arange(len(labels));
for j,f in enumerate(factors): ax.bar(xp+(j-1)*w,[paths[p][f]["mean"] for p in labels],w,label=f)
ax.axhline(0,color="#333",lw=.8); ax.set_xticks(xp,labels); ax.set_xlabel("加入顺序"); ax.set_ylabel("宏平均 F1 边际增益"); ax.set_title("路径依赖的边际增益（n=20）"); ax.text(0.01,0.98,"(a)",transform=ax.transAxes,ha="left",va="top",fontweight="bold"); ax.legend(frameon=False,ncol=3); save(fig,"submission_F4_paths")

# F5 Shapley and interactions with 95% CI
fig, (a,b)=plt.subplots(1,2,figsize=(7.4,3.4));
sv=[d["shapley"][f]["mean"] for f in factors]; sci=np.array([d["shapley"][f]["bootstrap_ci95"] for f in factors]).T; a.errorbar(factors,sv,yerr=np.vstack([np.array(sv)-sci[0],sci[1]-np.array(sv)]),fmt="o",ms=5,capsize=3,lw=1.3,color="#0072B2"); a.axhline(0,color="#333",lw=.8); a.set_ylabel("顺序平均边际"); a.set_title("Shapley 汇总"); a.text(0.98,0.98,"(b)",transform=a.transAxes,ha="right",va="top",fontweight="bold")
terms=["CG|P0","CG|P1","CP|G0","CP|G1","GP|C0","GP|C1","CGP"]; keys=["CG_given_P0","CG_given_P1","CP_given_G0","CP_given_G1","GP_given_C0","GP_given_C1","three_way"]; vals=np.array([d["interactions"][k]["mean"] for k in keys]); cis=np.array([d["interactions"][k]["bootstrap_ci95"] for k in keys]).T; b.errorbar(np.arange(7),vals,yerr=np.vstack([vals-cis[0],cis[1]-vals]),fmt="o",ms=4,capsize=3,lw=1.2,color="#D55E00"); b.axhline(0,color="#333",lw=.8); b.set_xticks(np.arange(7),terms,rotation=45,ha="right"); b.set_ylabel("交互差值"); b.set_title("条件/三阶交互"); b.text(0.01,0.98,"(c)",transform=b.transAxes,ha="left",va="top",fontweight="bold"); b.annotate("CGP 0.5925 [0.5260, 0.6620]",xy=(6,vals[-1]),xytext=(3.0,.72),arrowprops={"arrowstyle":"->","lw":.8},fontsize=7); fig.suptitle("路径汇总与交互审计"); fig.tight_layout(); save(fig,"submission_F5_interactions")

# F6 v011 concise audit
audit=json.loads((ROOT/"docs/validation/v011_n20_logits_features.json").read_text(encoding="utf-8"))["seeds"]; mats=np.array([r["confusion"] for r in audit]);
def macro_f1(cm):
    cm=np.asarray(cm,float); tp=np.diag(cm); p=tp/(cm.sum(0)+1e-12); q=tp/(cm.sum(1)+1e-12); return float(np.mean(2*p*q/(p+q+1e-12)))
fig=plt.figure(figsize=(7.4,3.6)); gs=fig.add_gridspec(1,3,wspace=.35); a=fig.add_subplot(gs[0,0]); f1=np.array([macro_f1(r["confusion"]) for r in audit]); a.scatter(np.arange(20),f1,s=22,color="#0072B2"); a.axhline(1/6,color="#555",ls="--",lw=1); a.set_xlabel("种子"); a.set_ylabel("v011 宏平均 F1"); a.set_title("17/20 为 0.1667"); a.text(0.01,0.98,"(a)",transform=a.transAxes,ha="left",va="top",fontweight="bold")
b=fig.add_subplot(gs[0,1]); counts=np.array([r["prediction_counts"] for r in audit]); b.imshow(counts.T,aspect="auto",cmap="Blues"); b.set_xlabel("种子"); b.set_ylabel("预测类别"); b.set_yticks([0,1,2],["0","1","2"]); b.set_title("预测类别计数",pad=10); b.text(0.01,0.98,"(b)",transform=b.transAxes,ha="left",va="top",fontweight="bold")
c=fig.add_subplot(gs[0,2]); c.imshow(mats[0],cmap="Blues",vmin=0,vmax=50); c.set_xticks(range(3)); c.set_yticks(range(3)); c.set_xlabel("预测"); c.set_ylabel("真实"); c.set_title("代表性种子 s0"); c.text(0.01,0.98,"(c)",transform=c.transAxes,ha="left",va="top",fontweight="bold"); [c.text(j,i,str(mats[0,i,j]),ha="center",va="center") for i in range(3) for j in range(3)]
fig.subplots_adjust(top=0.78)
fig.suptitle("v011 种子依赖的塌缩审计",y=0.98); save(fig,"submission_F6_v011")

# F7 restrained robustness: operator, feature family, second classifier
op=json.loads((ROOT/"data/channel_operator_matrix/results.json").read_text(encoding="utf-8"))["summary"]; onames=list(op); ovals=[op[n]["macro_f1"] for n in onames]
fg=json.loads((ROOT/"data/feature_group_ablation/results.json").read_text(encoding="utf-8"))["summary"]; fgnames=["micro_doppler","amplitude_shape","joint"]; fgvals=[fg[n]["v111"]["macro_f1"] for n in fgnames]
svm=json.loads((ROOT/"data/svm_factorial/results.json").read_text(encoding="utf-8"))["summary"]; snames=["v000","v110","v111"]; svals=[svm[n]["macro_f1"] for n in snames]
fig,axes=plt.subplots(1,3,figsize=(8.2,3.2)); axes[0].bar(np.arange(len(onames)),ovals,color=["#0072B2","#009E73","#D55E00","#CC79A7","#E69F00"]); axes[0].axhline(1/3,color="#555",ls="--",lw=1); axes[0].set_xticks(np.arange(len(onames)),[dict(scalar="标量",amplitude_only="仅幅度",phase_only="仅相位",frequency_selective="频率选择性",time_varying="时变")[n] for n in onames]); axes[0].tick_params(axis="x",labelrotation=22,labelsize=8); [t.set_ha("right") for t in axes[0].get_xticklabels()]; axes[0].set_ylim(0,1.08); axes[0].set_ylabel("宏平均 F1"); axes[0].set_title("信道算子")
axes[1].bar(np.arange(len(fgnames)),fgvals,color=["#D55E00","#E69F00","#0072B2"]); axes[1].set_ylim(0,1.08); axes[1].set_xticks(np.arange(len(fgnames)),["微多普勒","幅度/形状","联合"]); axes[1].set_title("特征族")
axes[2].plot(snames,svals,"o-",color="#009E73",ms=5); axes[2].set_ylim(0,1.08); axes[2].set_ylabel("宏平均 F1"); axes[2].set_title("支持向量机检查点")
fig.suptitle("模型与表示条件下的稳健性"); fig.tight_layout(); save(fig,"submission_F7_robustness")

(OUT/"manifest.json").write_text(json.dumps({"source":"factorial_attribution_n20/results.json","figures":sorted(p.name for p in OUT.glob("submission_F*.png")),"dpi":450},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(f"rendered {len(list(OUT.glob('submission_F*.png')))} figures to {OUT}")
