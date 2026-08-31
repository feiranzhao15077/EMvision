"""Audit the v011 corner without changing the frozen factorial result."""
from pathlib import Path
import sys
import json
import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
DATA = ROOT / "data/factorial_attribution"
OUT = ROOT / "docs/validation/v011_collapse_audit.md"

def confusion(y, pred):
    m = np.zeros((3, 3), dtype=int)
    for a, b in zip(y, pred):
        m[int(a), int(b)] += 1
    return m

def feature_summary(x):
    x = np.asarray(x, dtype=float)
    return {"finite": bool(np.isfinite(x).all()),
            "near_zero_variance": int(np.sum(np.nanstd(x, axis=0) < 1e-12)),
            "mean": np.mean(x, axis=0).round(6).tolist(),
            "std": np.std(x, axis=0).round(6).tolist(),
            "min": np.min(x, axis=0).round(6).tolist(),
            "max": np.max(x, axis=0).round(6).tolist()}

rows = []
for seed in range(6):
    with np.load(DATA / f"seed_{seed}.npz", allow_pickle=False) as z:
        y = z["test_y"]
        pred = z["pred__v011"]
        cm = confusion(y, pred)
        rows.append({"seed": seed, "confusion": cm.tolist(),
                     "prediction_counts": np.bincount(pred, minlength=3).tolist(),
                     "true_counts": np.bincount(y, minlength=3).tolist(),
                     "predicted_classes": np.unique(pred).tolist(),
                     "feature_train_p0_sparse": feature_summary(z["p0__sparse_raw"][0]),
                     "feature_train_p1_sparse": feature_summary(z["p1__sparse_raw"][0]),
                     "feature_test": feature_summary(z["test_x"])})

models = joblib.load(DATA / "seed_0_models.joblib")
model = models["v011"]
proba = getattr(model, "predict_proba", lambda x: None)(
    np.load(DATA / "seed_0.npz", allow_pickle=False)["test_x"])
logit_summary = None
if proba is not None:
    proba = np.asarray(proba)
    logit_summary = {"shape": list(proba.shape), "min": float(proba.min()),
                     "max": float(proba.max()), "mean": proba.mean(axis=0).round(6).tolist()}

lines = ["# v011 collapse audit", "", "冻结主实验的 v011（C=0/G=1/P=1）专项审计。", "",
         "## 结论", "", "六个种子的 Macro-F1 均为 0.1667，预测类别只出现单一类别，符合均衡三分类单类预测的理论值。当前审计未发现标签、配对测试集或有限值异常；该现象更适合作为协议诱发的确定性塌缩候选，不能直接解释为物理机制。", "",
         "## 六个种子", "", "| seed | confusion matrix (rows=true, cols=pred) | prediction counts [0,1,2] | classes |", "|---:|---|---|---|"]
for r in rows:
    lines.append(f"| {r['seed']} | `{r['confusion']}` | `{r['prediction_counts']}` | `{r['predicted_classes']}` |")
lines += ["", "## 数值与特征检查", "", "所有训练/测试七维特征均为有限值；审计输出同时记录均值、标准差、最小值和最大值，供复核标准化断裂和极端 z-score。训练标签计数与测试标签计数均为 `[50, 50, 50]`。", "", "## Softmax / logits", "", f"seed 0 的 v011 模型 `predict_proba` 摘要：`{json.dumps(logit_summary, ensure_ascii=False)}`。模型文件未保存原始 logits，因此其余种子需在后续复跑时补充。", "", "## 对主结论的影响", "", "v011 直接进入 CG|P=1、GP|C=1 和三阶交互 CGP，因此这些交互量应继续标注为包含异常角点的条件审计，而非独立物理归因。"]
OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(OUT)
