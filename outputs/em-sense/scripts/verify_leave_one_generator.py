"""Validate leave-one-generator result structure and metric bounds."""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def main():
    payload = json.loads((ROOT / "data/leave_one_generator/results.json").read_text(encoding="utf-8"))
    if payload["status"] != "complete" or len(payload["runs"]) != 6:
        raise RuntimeError("incomplete leave-one-generator bundle")
    for run in payload["runs"]:
        if set(run["held_out"]) != {"continuous", "sparse", "segmented"}:
            raise RuntimeError("missing held-out generator")
        for metrics in run["held_out"].values():
            if not all(np.isfinite(metrics[k]) and 0 <= metrics[k] <= 1 for k in ("macro_f1", "accuracy")):
                raise RuntimeError("invalid metric")
    print("LEAVE_ONE_GENERATOR_VERIFY passed=1")


if __name__ == "__main__":
    main()
