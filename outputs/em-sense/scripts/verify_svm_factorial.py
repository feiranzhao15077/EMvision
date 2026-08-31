"""Validate SVM factorial result bounds."""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def main():
    p = json.loads((ROOT / "data/svm_factorial/results.json").read_text(encoding="utf-8"))
    if p["status"] != "complete" or len(p["runs"]) != 6:
        raise RuntimeError("incomplete SVM factorial result")
    for run in p["runs"]:
        if len(run["metrics"]) != 8:
            raise RuntimeError("missing SVM corner")
        for metric in run["metrics"].values():
            if not all(np.isfinite(metric[k]) and 0 <= metric[k] <= 1 for k in ("macro_f1", "accuracy")):
                raise RuntimeError("invalid SVM metric")
    print("SVM_FACTORIAL_VERIFY passed=1")


if __name__ == "__main__":
    main()
