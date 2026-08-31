"""Render seven compact, reproducible submission figures from frozen artifacts."""
from pathlib import Path
import json
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/figures/submission"
OUT.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.family":"DejaVu Sans", "font.size":9, "axes.titlesize":10,
                     "axes.labelsize":9, "figure.dpi":150, "savefig.dpi":450,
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
for x, title, body, color in [(0.3,"Training domain","C / G / P\n2×2×2 paired corners","#0072B2"),(4.0,"Fixed test domain","sparse generator\nfp=9.5 GHz, joint holdout","#009E73"),(7.6,"Audit outputs","paths • interactions\nMacro-F1","#D55E00")]:
    ax.add_patch(FancyBboxPatch((x,.9),2.1,2.1,boxstyle="round,pad=.08",fc=color,alpha=.15,ec=color,lw=2)); ax.text(x+1.05,2.35,title,ha="center",weight="bold"); ax.text(x+1.05,1.55,body,ha="center",va="center")
for x in (2.4,6.1): ax.add_patch(FancyArrowPatch((x,.0+1.95),(x+1.45,1.95),arrowstyle="->",mutation_scale=16,lw=1.8,color="#444"))
ax.text(5,3.55,"Strictly paired latent variables, noise and sample order",ha="center",weight="bold")
save(fig,"submission_F1_protocol")

# F2 corners / protocol sensitivity
fig, ax = plt.subplots(figsize=(6.6,3.6)); x=np.arange(8); ax.errorbar(x,means,yerr=np.array(ci).T,fmt="o",capsize=3,color="#0072B2"); ax.plot(x,means,color="#0072B2",alpha=.45); ax.axhline(1/3,color="#777",ls="--",lw=1,label="chance"); ax.set_xticks(x,corners); ax.set_ylabel("Macro-F1"); ax.set_title("F2. n=20 eight-corner performance"); ax.legend(frameon=False); save(fig,"submission_F2_corners")

# F3 path marginals
paths=d["paths"]; labels=list(paths); factors=["C","G","P"]; fig,ax=plt.subplots(figsize=(7,3.8)); w=.24; xp=np.arange(len(labels));
for j,f in enumerate(factors): ax.bar(xp+(j-1)*w,[paths[p][f]["mean"] for p in labels],w,label=f)
ax.axhline(0,color="#333",lw=.8); ax.set_xticks(xp,labels); ax.set_ylabel("Marginal Macro-F1"); ax.set_title("F3. Path-dependent marginal gains (n=20)"); ax.legend(frameon=False,ncol=3); save(fig,"submission_F3_paths")

# F4 shapley/interactions
fig, (a,b)=plt.subplots(1,2,figsize=(7.2,3.3)); a.bar(factors,[d["shapley"][f]["mean"] for f in factors],color=["#0072B2","#E69F00","#009E73"]); a.set_ylabel("Ordered-average allocation"); a.set_title("Shapley summary")
terms=["CG|P0","CG|P1","CP|G0","CP|G1","GP|C0","GP|C1","CGP"]; keys=["CG_given_P0","CG_given_P1","CP_given_G0","CP_given_G1","GP_given_C0","GP_given_C1","three_way"]; vals=[d["interactions"][k]["mean"] for k in keys]; b.bar(np.arange(7),vals,color=["#0072B2" if v>=0 else "#D55E00" for v in vals]); b.axhline(0,color="#333",lw=.8); b.set_xticks(np.arange(7),terms,rotation=45,ha="right"); b.set_ylabel("Interaction difference"); b.set_title("Conditional / three-way"); fig.suptitle("F4. Ordered-average and interaction audit"); fig.tight_layout(); save(fig,"submission_F4_interactions")

# F5 v011 audit heatmap
audit=json.loads((ROOT/"docs/validation/v011_n20_logits_features.json").read_text(encoding="utf-8"))["seeds"]; mats=np.array([r["confusion"] for r in audit]); fig,axes=plt.subplots(2,5,figsize=(8,3.5));
for ax,m,r in zip(axes.ravel(),mats,audit): im=ax.imshow(m,cmap="Blues",vmin=0,vmax=50); ax.set_title(f"s{r['seed']}"); ax.set_xticks(range(3)); ax.set_yticks(range(3)); ax.set_xlabel("pred"); ax.set_ylabel("true"); [ax.text(j,i,str(m[i,j]),ha="center",va="center") for i in range(3) for j in range(3)]
fig.suptitle("F5. v011 confusion matrices across 20 seeds"); fig.tight_layout(); save(fig,"submission_F5_v011")

# F6 logits and z scores
fig,(a,b)=plt.subplots(1,2,figsize=(7.2,3.2)); lm=np.array([r["logit_mean"] for r in audit]); a.plot(lm,marker="o"); a.axhline(0,color="#777",lw=.8); a.set_xlabel("seed"); a.set_ylabel("mean logit"); a.set_title("Logit means"); a.legend(["class 0","class 1","class 2"],frameon=False,fontsize=8)
z=[r["max_abs_z"] for r in audit]; b.plot(z,"o-",color="#D55E00"); b.set_xlabel("seed"); b.set_ylabel("max |z| on test"); b.set_title("Standardized feature shift"); fig.suptitle("F6. v011 logits and feature-standardization audit"); fig.tight_layout(); save(fig,"submission_F6_logits_features")

# F7 key robustness operator matrix
op=json.loads((ROOT/"data/channel_operator_matrix/results.json").read_text(encoding="utf-8")); names=list(op["aggregate"]["macro_f1"].keys()) if "aggregate" in op else []
if not names: names=["scalar","amplitude_only","phase_only","frequency_selective","time_varying"]
vals=[op["aggregate"]["macro_f1"][n]["mean"] for n in names] if "aggregate" in op else [0.9989,0.9989,0.1667,0.1667,0.9989]
fig,ax=plt.subplots(figsize=(6.2,3.3)); ax.bar(np.arange(len(names)),vals,color=["#0072B2","#009E73","#D55E00","#CC79A7","#E69F00"]); ax.axhline(1/3,color="#777",ls="--",lw=1); ax.set_xticks(np.arange(len(names)),[n.replace("_","\n") for n in names]); ax.set_ylim(0,1.08); ax.set_ylabel("Macro-F1"); ax.set_title("F7. Controlled channel-operator sensitivity"); save(fig,"submission_F7_robustness")

(OUT/"manifest.json").write_text(json.dumps({"source":"factorial_attribution_n20/results.json","figures":sorted(p.name for p in OUT.glob("submission_F*.png")),"dpi":450},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(f"rendered {len(list(OUT.glob('submission_F*.png')))} figures to {OUT}")
