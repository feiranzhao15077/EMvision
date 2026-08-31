"""Validate pairing ablation result bounds."""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def main():
    p = json.loads((ROOT / "data/pairing_ablation/results.json").read_text(encoding="utf-8"))
    if p["status"] != "complete" or len(p["runs"]) != 6:
        raise RuntimeError("incomplete pairing ablation")
    for run in p["runs"]:
        for group in ("paired", "independent"):
            if not all(np.isfinite(run[group][k]) and 0 <= run[group][k] <= 1 for k in ("macro_f1", "accuracy")):
                raise RuntimeError("invalid pairing metric")
    print("PAIRING_ABLATION_VERIFY passed=1")


if __name__ == "__main__":
    main()
