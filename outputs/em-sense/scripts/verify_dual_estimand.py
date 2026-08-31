"""Verify the frozen dual-estimand result bundle without rerunning models."""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def main():
    payload = json.loads((ROOT / "data/dual_estimand/results.json").read_text(encoding="utf-8"))
    if payload["status"] != "complete" or len(payload["runs"]) != 6:
        raise RuntimeError("dual-estimand result bundle is incomplete")
    for run in payload["runs"]:
        for kind in ("evaluation", "retraining"):
            item = run[kind]
            values = item["values"]
            if set(values) != {"v000", "v100", "v010", "v110", "v001", "v101", "v011", "v111"}:
                raise RuntimeError(f"missing corner in {kind} seed {run['seed']}")
            if not all(0.0 <= float(v) <= 1.0 and np.isfinite(v) for v in values.values()):
                raise RuntimeError(f"invalid metric in {kind} seed {run['seed']}")
            if abs(item["efficiency_residual"]) > 1e-12:
                raise RuntimeError(f"Shapley efficiency failed in {kind} seed {run['seed']}")
    print("DUAL_ESTIMAND_VERIFY passed=1")


if __name__ == "__main__":
    main()
