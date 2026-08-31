"""Validate feature-group ablation output."""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def main():
    p = json.loads((ROOT / "data/feature_group_ablation/results.json").read_text(encoding="utf-8"))
    if p["status"] != "complete" or len(p["runs"]) != 6:
        raise RuntimeError("incomplete feature-group ablation")
    for run in p["runs"]:
        for group in run["groups"].values():
            for metric in group.values():
                if not all(np.isfinite(metric[k]) and 0 <= metric[k] <= 1 for k in ("macro_f1", "accuracy")):
                    raise RuntimeError("invalid feature-group metric")
    print("FEATURE_GROUP_VERIFY passed=1")


if __name__ == "__main__":
    main()
